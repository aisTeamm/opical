"""분석 코어: 음성 파일 하나 → ai_schemas.CallbackPayload.

convert → stt → metrics(+grade) → llm. AI 서버·데모·CLI가 공유한다.
- 등급(estimated_level)은 rule_v1만 계산한다 (절대 규칙 2·3).
- stt_raw가 주어지면 받아쓰기를 호출하지 않는다 (절대 규칙 6).
- 받아쓰기: azure_enabled면 Azure(발음 평가) → 예비 OpenAI, 아니면 선택한 OpenAI 모델 → 예비 모델.
- 시간 지표는 timing_source(기본 vad)에서, 단어·필러는 받아쓴 텍스트에서 계산한다.
- 로그에는 job_id·단계·소요 시간·오류 종류만 남긴다 (음성·텍스트 금지).
"""

import logging
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ai_schemas import (
    AnalyzeContext,
    AnalyzeError,
    AnalyzeResult,
    CallbackPayload,
    Correction,
    ErrorCode,
    Evaluation,
    ModelAnswer,
    OpicLevel,
    ProcessingMeta,
    Pronunciation,
    Question,
    Scores,
    Transcript,
)
from ai_schemas import Word as ContractWord
from core.config import Settings, get_settings
from core.grading.predict import next_level, predict_level
from core.model_catalog import ModelOption, load_catalog
from worker.audio import UnsupportedAudio, ensure_wav_16k_mono, load_pcm
from worker.llm import evaluate as llm_evaluate
from worker.metrics import timing as timing_mod
from worker.metrics.summary import contract_metrics, grade_features
from worker.metrics.text import tokenize
from worker.metrics.types import Word
from worker.metrics.vad import speech_segments
from worker.stt import azure as azure_stt
from worker.stt import openai_stt
from worker.stt.azure import SttResult
from worker.stt.raw import from_raw, to_raw

log = logging.getLogger(__name__)

STAGES = ("convert", "stt", "metrics", "llm")

RETRYABLE = {
    ErrorCode.AUDIO_NOT_FOUND: False,
    ErrorCode.UNSUPPORTED_FORMAT: False,
    ErrorCode.AUDIO_TOO_SHORT: False,
    ErrorCode.NO_SPEECH: False,
    ErrorCode.STT_FAILED: True,
    ErrorCode.LLM_FAILED: True,
    ErrorCode.TIMEOUT: True,
    ErrorCode.INTERNAL: True,
}

# AnalyzeError.message — 사용자에게 보여도 되는 고정 문구만 쓴다
MESSAGES = {
    ErrorCode.AUDIO_NOT_FOUND: "음성 파일을 찾을 수 없습니다.",
    ErrorCode.UNSUPPORTED_FORMAT: "음성 파일을 읽을 수 없습니다. 다른 형식으로 다시 올려 주세요.",
    ErrorCode.AUDIO_TOO_SHORT: "답변이 너무 짧습니다. 조금 더 길게 말해 주세요.",
    ErrorCode.NO_SPEECH: "음성이 인식되지 않았습니다. 마이크를 확인하고 다시 녹음해 주세요.",
    ErrorCode.STT_FAILED: "음성 인식에 실패했습니다. 잠시 후 다시 시도해 주세요.",
    ErrorCode.LLM_FAILED: "평가 생성에 실패했습니다. 잠시 후 다시 시도해 주세요.",
    ErrorCode.TIMEOUT: "분석 시간이 초과되었습니다. 다시 시도해 주세요.",
    ErrorCode.INTERNAL: "분석 중 오류가 발생했습니다. 다시 시도해 주세요.",
}

OnStage = Callable[[str], None]
AzureFn = Callable[[Path, Settings, float], SttResult]
OpenAiSttFn = Callable[[Path, ModelOption, Settings], SttResult]
LlmFn = Callable[..., llm_evaluate.LlmEvaluation]


class UnknownModel(ValueError):
    """목록(core/models.yaml) 밖 모델 — 호출 측이 미리 검증해야 한다."""


@dataclass
class AnalysisOutcome:
    payload: CallbackPayload
    grade_evidence: list[dict[str, Any]]
    stt_raw: dict[str, Any] | None
    timings_ms: dict[str, int] = field(default_factory=dict)
    models: dict[str, Any] = field(default_factory=dict)


class _Fail(Exception):
    def __init__(self, code: ErrorCode) -> None:
        super().__init__(code.value)
        self.code = code


def _azure(wav: Path, s: Settings, timeout_sec: float) -> SttResult:
    if not s.azure_speech_key:
        raise azure_stt.AzureSttError("AZURE_SPEECH_KEY not set")
    return azure_stt.recognize(
        str(wav), s.azure_speech_key, s.azure_speech_region, s.azure_speech_language, timeout_sec
    )


def _openai(wav: Path, model: ModelOption, s: Settings) -> SttResult:
    return openai_stt.transcribe(wav, model, s)


def _llm(*args: Any, **kw: Any) -> llm_evaluate.LlmEvaluation:
    return llm_evaluate.evaluate(*args, **kw)


def resolve_model(kind: str, model_id: str) -> ModelOption:
    opt = load_catalog().get(kind, model_id)  # type: ignore[arg-type]
    if opt is None:
        raise UnknownModel(f"{kind}:{model_id}")
    return opt


def to_contract_words(words: list[Word]) -> list[ContractWord]:
    return [
        ContractWord(
            word=w.w,
            start=round(w.start_ms / 1000, 3),
            end=round(w.end_ms / 1000, 3),
            accuracy=w.accuracy,
        )
        for w in words
    ]


def to_pronunciation(scores: dict[str, float]) -> Pronunciation | None:
    if "AccuracyScore" not in scores or "FluencyScore" not in scores:
        return None
    return Pronunciation(
        accuracy=scores["AccuracyScore"],
        fluency=scores["FluencyScore"],
        prosody=scores.get("ProsodyScore"),
    )


def speech_timing(wav: Path, stt: SttResult, s: Settings) -> timing_mod.SpeechTiming:
    if s.timing_source == "words" and stt.words:
        return timing_mod.from_words(stt.words)
    samples, rate = load_pcm(wav)
    return timing_mod.from_segments(
        speech_segments(
            samples, rate,
            frame_ms=s.vad_frame_ms, margin_db=s.vad_margin_db, floor_dbfs=s.vad_floor_dbfs,
            merge_gap_ms=s.vad_merge_gap_ms, min_speech_ms=s.vad_min_speech_ms,
        )
    )


def analyze(
    audio_path: Path,
    question: Question,
    context: AnalyzeContext,
    *,
    job_id: str,
    attempt: int = 1,
    settings: Settings | None = None,
    on_stage: OnStage | None = None,
    stt_raw: dict[str, Any] | None = None,
    stt_model: str | None = None,
    llm_model: str | None = None,
    stt_azure: AzureFn = _azure,
    stt_openai: OpenAiSttFn = _openai,
    llm: LlmFn = _llm,
) -> AnalysisOutcome:
    s = settings or get_settings()
    stt_opt = resolve_model("stt", stt_model or s.openai_stt_model)
    llm_opt = resolve_model("llm", llm_model or s.openai_feedback_model)
    started_at = datetime.now(UTC)
    deadline = time.monotonic() + s.analysis_timeout_sec
    meta: dict[str, str | None] = {"stt_provider": None, "llm_model": None}
    evidence: list[dict[str, Any]] = []
    timings: dict[str, int] = {}
    stt: SttResult | None = None

    def stage(name: str) -> float:
        if time.monotonic() > deadline:
            raise _Fail(ErrorCode.TIMEOUT)
        if on_stage:
            on_stage(name)
        log.info("job=%s attempt=%s stage=%s", job_id, attempt, name)
        return time.monotonic()

    def done(name: str, t0: float) -> None:
        timings[name] = round((time.monotonic() - t0) * 1000)
        log.info("job=%s stage=%s ms=%d", job_id, name, timings[name])

    def payload(**kw: Any) -> CallbackPayload:
        return CallbackPayload(
            job_id=job_id,
            attempt=attempt,
            meta=ProcessingMeta(started_at=started_at, finished_at=datetime.now(UTC), **meta),
            **kw,
        )

    with tempfile.TemporaryDirectory(prefix="opical-ai-") as tmp:
        try:
            t0 = stage("convert")
            try:
                wav = ensure_wav_16k_mono(Path(audio_path), Path(tmp))
            except UnsupportedAudio as e:
                raise _Fail(ErrorCode.UNSUPPORTED_FORMAT) from e
            done("convert", t0)

            t0 = stage("stt")
            if stt_raw is not None:
                stt = from_raw(stt_raw, load_catalog())
            else:
                stt = _run_stt(wav, s, stt_opt, deadline, stt_azure, stt_openai, job_id)
            meta["stt_provider"] = stt.engine
            done("stt", t0)

            t0 = stage("metrics")
            tokens = tokenize(stt.text)
            timing = speech_timing(wav, stt, s)
            if not tokens or timing.span_sec <= 0:
                raise _Fail(ErrorCode.NO_SPEECH)
            if timing.span_sec < s.min_speech_sec:
                raise _Fail(ErrorCode.AUDIO_TOO_SHORT)
            metrics = contract_metrics(tokens, timing, s)
            pron = to_pronunciation(stt.scores) if stt.engine == "azure" else None
            grade = predict_level(grade_features(tokens, timing, pron.fluency if pron else None, s))
            evidence = [asdict(e) for e in grade.evidence]
            answer_level: OpicLevel = context.target_level or next_level(grade.level)
            done("metrics", t0)

            t0 = stage("llm")
            meta["llm_model"] = llm_opt.id
            try:
                ev = llm(
                    question, stt.text, metrics, grade.level, answer_level, context, s,
                    model=llm_opt,
                )
            except llm_evaluate.LlmFailed as e:
                log.warning("job=%s llm failed: %s", job_id, e)
                raise _Fail(ErrorCode.LLM_FAILED) from e
            done("llm", t0)
            if time.monotonic() > deadline:
                raise _Fail(ErrorCode.TIMEOUT)

            result = AnalyzeResult(
                transcript=Transcript(text=stt.text, words=to_contract_words(stt.words)),
                metrics=metrics,
                pronunciation=pron,
                evaluation=Evaluation(
                    estimated_level=grade.level,
                    scores=Scores(**ev.scores.model_dump()),
                    summary=ev.summary,
                    strengths=ev.strengths,
                    weaknesses=ev.weaknesses,
                ),
                corrections=[Correction(**c.model_dump()) for c in ev.corrections],
                model_answer=ModelAnswer(text=ev.model_answer, level=answer_level),
            )
            out = payload(status="done", result=result)
        except _Fail as f:
            log.info("job=%s failed code=%s", job_id, f.code.value)
            out = _failed(payload, f.code)
        except Exception as e:
            log.error("job=%s internal error: %s", job_id, type(e).__name__)
            out = _failed(payload, ErrorCode.INTERNAL)
    return AnalysisOutcome(
        payload=out,
        grade_evidence=evidence,
        stt_raw=to_raw(stt) if stt else None,
        timings_ms=timings,
        models={
            "stt": meta["stt_provider"],
            "llm": meta["llm_model"],
            "stt_reused": stt_raw is not None,
        },
    )


def _failed(payload: Callable[..., CallbackPayload], code: ErrorCode) -> CallbackPayload:
    return payload(
        status="failed",
        error=AnalyzeError(code=code, message=MESSAGES[code], retryable=RETRYABLE[code]),
    )


def failed_payload(
    job_id: str, attempt: int, code: ErrorCode, started_at: datetime
) -> CallbackPayload:
    """분석 밖(음성 다운로드 등)에서 실패했을 때의 계약 응답."""
    meta = ProcessingMeta(started_at=started_at, finished_at=datetime.now(UTC))
    return _failed(
        lambda **kw: CallbackPayload(job_id=job_id, attempt=attempt, meta=meta, **kw), code
    )


def _run_stt(
    wav: Path,
    s: Settings,
    stt_opt: ModelOption,
    deadline: float,
    stt_azure: AzureFn,
    stt_openai: OpenAiSttFn,
    job_id: str,
) -> SttResult:
    """시도 순서: [Azure(켜짐일 때)] → 선택 모델 → 예비 모델 (중복 제외)."""
    fallback = resolve_model("stt", s.openai_stt_fallback_model)
    attempts: list[tuple[str, Callable[[], SttResult]]] = []
    if s.azure_enabled:
        attempts.append(("azure", lambda: stt_azure(wav, s, max(deadline - time.monotonic(), 1.0))))
    for opt in dict.fromkeys([stt_opt.id, fallback.id]):
        model = resolve_model("stt", opt)
        attempts.append((f"openai:{opt}", lambda m=model: stt_openai(wav, m, s)))

    for name, fn in attempts:
        if time.monotonic() > deadline:
            raise _Fail(ErrorCode.TIMEOUT)
        try:
            return fn()
        except Exception as e:
            log.warning("job=%s stt %s failed (%s)", job_id, name, type(e).__name__)
    raise _Fail(ErrorCode.STT_FAILED)

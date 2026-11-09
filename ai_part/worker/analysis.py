"""분석 코어: 음성 파일 하나 → ai_schemas.CallbackPayload.

convert → stt → metrics(+grade) → llm. AI 서버·데모·CLI가 공유한다.
- 등급(estimated_level)은 rule_v1만 계산한다 (절대 규칙 2·3).
- azure_raw가 주어지면 STT를 호출하지 않는다 (절대 규칙 6).
- 로그에는 job_id·단계·소요 시간·오류 종류만 남긴다 (음성·텍스트 금지).
"""

import logging
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass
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
    Metrics,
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
from worker.audio import UnsupportedAudio, ensure_wav_16k_mono
from worker.llm import evaluate as llm_evaluate
from worker.metrics.pause import speech_span_sec
from worker.metrics.summary import contract_metrics, grade_features
from worker.metrics.types import Word
from worker.stt import azure as azure_stt
from worker.stt import whisper as whisper_stt
from worker.stt.azure import SttResult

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
WhisperFn = Callable[[Path, Settings], SttResult]
LlmFn = Callable[..., llm_evaluate.LlmEvaluation]


@dataclass
class AnalysisOutcome:
    payload: CallbackPayload
    grade_evidence: list[dict[str, Any]]
    azure_raw: list[dict[str, Any]] | None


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


def _llm(*args: Any) -> llm_evaluate.LlmEvaluation:
    return llm_evaluate.evaluate(*args)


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


def analyze(
    audio_path: Path,
    question: Question,
    context: AnalyzeContext,
    *,
    job_id: str,
    attempt: int = 1,
    settings: Settings | None = None,
    on_stage: OnStage | None = None,
    azure_raw: list[dict[str, Any]] | None = None,
    stt_azure: AzureFn = _azure,
    stt_whisper: WhisperFn = whisper_stt.transcribe,
    llm: LlmFn = _llm,
) -> AnalysisOutcome:
    s = settings or get_settings()
    started_at = datetime.now(UTC)
    deadline = time.monotonic() + s.analysis_timeout_sec
    meta: dict[str, str | None] = {"stt_provider": None, "llm_model": None}
    evidence: list[dict[str, Any]] = []
    raw_out: list[dict[str, Any]] | None = None

    def stage(name: str) -> float:
        if time.monotonic() > deadline:
            raise _Fail(ErrorCode.TIMEOUT)
        if on_stage:
            on_stage(name)
        log.info("job=%s attempt=%s stage=%s", job_id, attempt, name)
        return time.monotonic()

    def done(name: str, t0: float) -> None:
        log.info("job=%s stage=%s ms=%d", job_id, name, (time.monotonic() - t0) * 1000)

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
            stt = _run_stt(wav, s, azure_raw, deadline, stt_azure, stt_whisper, job_id)
            meta["stt_provider"] = stt.engine
            raw_out = stt.raw or None
            done("stt", t0)
            if not stt.words:
                raise _Fail(ErrorCode.NO_SPEECH)
            if speech_span_sec(stt.words) < s.min_speech_sec:
                raise _Fail(ErrorCode.AUDIO_TOO_SHORT)

            t0 = stage("metrics")
            metrics: Metrics = contract_metrics(stt.words, s)
            pron = to_pronunciation(stt.scores) if stt.engine == "azure" else None
            grade = predict_level(grade_features(stt.words, pron.fluency if pron else None, s))
            evidence = [asdict(e) for e in grade.evidence]
            answer_level: OpicLevel = context.target_level or next_level(grade.level)
            done("metrics", t0)

            t0 = stage("llm")
            meta["llm_model"] = s.openai_feedback_model
            try:
                ev = llm(question, stt.text, metrics, grade.level, answer_level, context, s)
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
    return AnalysisOutcome(payload=out, grade_evidence=evidence, azure_raw=raw_out)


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
    azure_raw: list[dict[str, Any]] | None,
    deadline: float,
    stt_azure: AzureFn,
    stt_whisper: WhisperFn,
    job_id: str,
) -> SttResult:
    if azure_raw:
        return azure_stt.parse_segments(azure_raw)
    try:
        return stt_azure(wav, s, max(deadline - time.monotonic(), 1.0))
    except Exception as e:
        log.warning("job=%s azure stt failed (%s), using whisper", job_id, type(e).__name__)
    if time.monotonic() > deadline:
        raise _Fail(ErrorCode.TIMEOUT)
    try:
        return stt_whisper(wav, s)
    except Exception as e:
        log.warning("job=%s whisper stt failed (%s)", job_id, type(e).__name__)
        raise _Fail(ErrorCode.STT_FAILED) from e

from pathlib import Path

import pytest

from ai_schemas import AnalyzeContext, CallbackPayload, ErrorCode, OpicLevel
from core.config import get_settings
from core.grading.predict import next_level
from tests.conftest import CONTEXT, QUESTION, azure_result, make_words
from worker.analysis import analyze
from worker.llm.evaluate import LlmFailed


def boom(*_: object) -> None:
    raise RuntimeError("down")


def run(wav: Path, **kw):  # type: ignore[no-untyped-def]
    kw.setdefault("stt_azure", lambda *_: azure_result())
    kw.setdefault("stt_whisper", boom)
    return analyze(wav, QUESTION, kw.pop("context", CONTEXT), job_id="j1", **kw)


def roundtrip(p: CallbackPayload) -> None:
    """백엔드가 받는 것과 같은 방식으로 계약 검증."""
    CallbackPayload.model_validate_json(p.model_dump_json())


def test_done_payload(wav_file: Path, llm_ok) -> None:
    stages: list[str] = []
    out = run(wav_file, llm=llm_ok, on_stage=stages.append)
    p = out.payload
    roundtrip(p)
    assert p.status == "done" and p.error is None
    assert stages == ["convert", "stt", "metrics", "llm"]
    r = p.result
    assert r.pronunciation.fluency == 75.0 and r.pronunciation.prosody == 70.0
    assert r.metrics.word_count == 40 and r.metrics.filler_count == 3
    assert r.transcript.words[1].start == 0.5  # ms → 초
    assert r.corrections[0].category == "grammar"
    assert p.meta.stt_provider == "azure"
    assert p.meta.llm_model == get_settings().openai_feedback_model
    assert out.grade_evidence and out.azure_raw == [{"seg": 1}]


def test_level_comes_from_rules_not_llm(wav_file: Path, llm_ok) -> None:
    out = run(wav_file, llm=llm_ok)
    level = out.payload.result.evaluation.estimated_level
    assert out.payload.result.model_answer.level == next_level(level)
    assert run(wav_file, llm=llm_ok).payload.result.evaluation.estimated_level == level


def test_model_answer_uses_target_level(wav_file: Path, llm_ok) -> None:
    ctx = AnalyzeContext(self_level=4, target_level=OpicLevel.AL)
    out = run(wav_file, llm=llm_ok, context=ctx)
    assert out.payload.result.model_answer.level == OpicLevel.AL


def test_llm_receives_rule_level(wav_file: Path, llm_ok) -> None:
    seen = {}

    def spy(q, text, metrics, level, answer_level, ctx, s):  # type: ignore[no-untyped-def]
        seen.update(level=level, answer_level=answer_level)
        return llm_ok()

    out = run(wav_file, llm=spy)
    assert seen["level"] == out.payload.result.evaluation.estimated_level


def test_azure_raw_skips_stt(wav_file: Path, llm_ok) -> None:
    raw = [
        {
            "NBest": [
                {
                    "Display": "Hello there.",
                    "PronunciationAssessment": {"AccuracyScore": 90.0, "FluencyScore": 80.0},
                    "Words": [
                        {"Word": "hello", "Offset": 0, "Duration": 5_000_000},
                        {"Word": "there", "Offset": 110_000_000, "Duration": 5_000_000},
                    ],
                }
            ]
        }
    ]
    out = run(wav_file, llm=llm_ok, azure_raw=raw, stt_azure=boom)
    assert out.payload.status == "done"
    assert out.payload.result.transcript.text == "Hello there."


@pytest.mark.parametrize(
    ("words", "code"),
    [([], ErrorCode.NO_SPEECH), (make_words(n=10), ErrorCode.AUDIO_TOO_SHORT)],
)
def test_short_or_silent(wav_file: Path, llm_ok, words, code) -> None:  # type: ignore[no-untyped-def]
    out = run(wav_file, llm=llm_ok, stt_azure=lambda *_: azure_result(words))
    roundtrip(out.payload)
    assert out.payload.status == "failed"
    assert out.payload.error.code == code
    assert out.payload.error.retryable is False


def test_llm_failed(wav_file: Path) -> None:
    def fail(*_: object) -> None:
        raise LlmFailed("invalid_output")

    out = run(wav_file, llm=fail)
    roundtrip(out.payload)
    assert out.payload.error.code == ErrorCode.LLM_FAILED
    assert out.payload.error.retryable is True
    assert out.grade_evidence  # 등급 근거는 남아 있다 (데모 표시용)


def test_unsupported_format(tmp_path: Path, llm_ok, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    bad = tmp_path / "x.webm"
    bad.write_bytes(b"not audio")
    monkeypatch.setattr("worker.audio.shutil.which", lambda _: None)
    out = run(bad, llm=llm_ok)
    assert out.payload.error.code == ErrorCode.UNSUPPORTED_FORMAT


# --- US5: 실패 대응 ---


def test_azure_fails_whisper_fallback(wav_file: Path, llm_ok) -> None:
    from worker.stt.azure import SttResult

    def whisper(*_: object) -> SttResult:
        return SttResult(text="hi", words=make_words(), scores={}, raw=[], engine="whisper")

    out = run(wav_file, llm=llm_ok, stt_azure=boom, stt_whisper=whisper)
    roundtrip(out.payload)
    assert out.payload.status == "done"
    assert out.payload.result.pronunciation is None
    assert out.payload.meta.stt_provider == "whisper"
    assert out.azure_raw is None
    fl = next(e for e in out.grade_evidence if e["metric"] == "fluency")
    assert fl["passed"] is None


def test_both_stt_fail(wav_file: Path, llm_ok) -> None:
    out = run(wav_file, llm=llm_ok, stt_azure=boom, stt_whisper=boom)
    assert out.payload.error.code == ErrorCode.STT_FAILED
    assert out.payload.error.retryable is True


def test_timeout(wav_file: Path, llm_ok) -> None:
    s = get_settings().model_copy(update={"analysis_timeout_sec": -1})
    out = run(wav_file, llm=llm_ok, settings=s)
    assert out.payload.error.code == ErrorCode.TIMEOUT


def test_internal_error_hides_details(wav_file: Path) -> None:
    def crash(*_: object) -> None:
        raise ValueError("secret transcript text")

    out = run(wav_file, llm=crash)
    assert out.payload.error.code == ErrorCode.INTERNAL
    assert "secret" not in out.payload.model_dump_json()

from pathlib import Path

import pytest

from ai_schemas import AnalyzeContext, CallbackPayload, ErrorCode, OpicLevel
from core.config import get_settings
from core.grading.predict import next_level
from tests.conftest import CONTEXT, QUESTION, TRANSCRIPT, azure_result, openai_result
from worker.analysis import UnknownModel, analyze
from worker.llm.evaluate import LlmFailed


def boom(*_: object, **__: object) -> None:
    raise RuntimeError("down")


def run(wav: Path, **kw):  # type: ignore[no-untyped-def]
    kw.setdefault("stt_openai", lambda wav, model, s: openai_result(model.id))
    kw.setdefault("stt_azure", boom)
    return analyze(wav, QUESTION, kw.pop("context", CONTEXT), job_id="j1", **kw)


def roundtrip(p: CallbackPayload) -> None:
    """백엔드가 받는 것과 같은 방식으로 계약 검증."""
    CallbackPayload.model_validate_json(p.model_dump_json())


def test_done_without_azure(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    stages: list[str] = []
    out = run(wav_file, llm=llm_ok, on_stage=stages.append, stt_azure=boom)
    p = out.payload
    roundtrip(p)
    assert p.status == "done" and p.error is None
    assert stages == ["convert", "stt", "metrics", "llm"]
    r = p.result
    assert r.pronunciation is None  # Azure 꺼짐 → 발음 평가 없음
    assert r.metrics.word_count == 41 and r.metrics.filler_count == 3
    assert r.metrics.duration_sec == pytest.approx(32.2, abs=0.1)  # VAD
    assert r.metrics.long_pause_count == 1
    assert r.transcript.words == []
    assert p.meta.stt_provider == "openai:gpt-4o-mini-transcribe"
    assert p.meta.llm_model == get_settings().openai_feedback_model
    fl = next(e for e in out.grade_evidence if e["metric"] == "fluency")
    assert fl["passed"] is None  # 발음 기준은 판정 불가
    assert set(out.timings_ms) == {"convert", "stt", "metrics", "llm"}
    assert out.models == {
        "stt": "openai:gpt-4o-mini-transcribe", "llm": "gpt-5-mini", "stt_reused": False
    }
    assert out.stt_raw == {"engine": "openai:gpt-4o-mini-transcribe", "data": {"text": TRANSCRIPT}}


def test_selected_models_are_used(wav_file: Path) -> None:
    seen = {}

    def llm(*args, model, **kw):  # type: ignore[no-untyped-def]
        seen["llm"] = model.id
        from tests.conftest import LLM_JSON
        from worker.llm.evaluate import LlmEvaluation

        return LlmEvaluation.model_validate(LLM_JSON)

    out = run(wav_file, llm=llm, stt_model="gpt-4o-transcribe", llm_model="gpt-5-nano")
    assert out.payload.meta.stt_provider == "openai:gpt-4o-transcribe"
    assert out.payload.meta.llm_model == "gpt-5-nano" == seen["llm"]


def test_unknown_model_rejected(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(UnknownModel):
        run(wav_file, llm=llm_ok, llm_model="gpt-99")


def test_metrics_same_across_stt_models(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    a = run(wav_file, llm=llm_ok, stt_model="gpt-4o-mini-transcribe").payload.result
    b = run(wav_file, llm=llm_ok, stt_model="gpt-transcribe").payload.result
    assert a.metrics == b.metrics
    assert a.evaluation.estimated_level == b.evaluation.estimated_level


def test_level_comes_from_rules_not_llm(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    out = run(wav_file, llm=llm_ok)
    level = out.payload.result.evaluation.estimated_level
    assert out.payload.result.model_answer.level == next_level(level)


def test_model_answer_uses_target_level(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    ctx = AnalyzeContext(self_level=4, target_level=OpicLevel.AL)
    out = run(wav_file, llm=llm_ok, context=ctx)
    assert out.payload.result.model_answer.level == OpicLevel.AL


def test_stt_raw_skips_stt(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    first = run(wav_file, llm=llm_ok)
    again = run(wav_file, llm=llm_ok, stt_raw=first.stt_raw, stt_openai=boom, llm_model="gpt-5")
    assert again.payload.status == "done"
    assert again.models["stt_reused"] is True
    assert again.payload.result.metrics == first.payload.result.metrics
    assert again.payload.result.evaluation.estimated_level == (
        first.payload.result.evaluation.estimated_level
    )
    assert again.payload.meta.llm_model == "gpt-5"


def test_selected_model_fails_then_fallback(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    def stt(wav, model, s):  # type: ignore[no-untyped-def]
        if model.id != "whisper-1":
            raise RuntimeError("down")
        return openai_result("whisper-1")

    out = run(wav_file, llm=llm_ok, stt_openai=stt)
    assert out.payload.status == "done"
    assert out.payload.meta.stt_provider == "openai:whisper-1"


def test_all_stt_fail(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    out = run(wav_file, llm=llm_ok, stt_openai=boom)
    assert out.payload.error.code == ErrorCode.STT_FAILED
    assert out.payload.error.retryable is True


def test_azure_enabled_gives_pronunciation(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    s = get_settings().model_copy(update={"azure_enabled": True})
    out = run(wav_file, llm=llm_ok, settings=s, stt_azure=lambda *_: azure_result())
    p = out.payload
    assert p.meta.stt_provider == "azure"
    assert p.result.pronunciation.fluency == 75.0
    assert out.stt_raw == {"engine": "azure", "data": [{"seg": 1}]}


def test_azure_enabled_but_fails_uses_openai(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    s = get_settings().model_copy(update={"azure_enabled": True})
    out = run(wav_file, llm=llm_ok, settings=s, stt_azure=boom)
    assert out.payload.meta.stt_provider == "openai:gpt-4o-mini-transcribe"
    assert out.payload.result.pronunciation is None


def test_azure_not_called_when_disabled(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    called = []
    run(wav_file, llm=llm_ok, stt_azure=lambda *a: called.append(a))
    assert called == []


def test_no_speech_from_silent_audio(silent_wav: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    out = run(silent_wav, llm=llm_ok)
    roundtrip(out.payload)
    assert out.payload.error.code == ErrorCode.NO_SPEECH
    assert out.payload.error.retryable is False


def test_no_speech_from_empty_text(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    out = run(wav_file, llm=llm_ok, stt_openai=lambda *_: openai_result(text="  "))
    assert out.payload.error.code == ErrorCode.NO_SPEECH


def test_too_short(short_wav: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    out = run(short_wav, llm=llm_ok)
    assert out.payload.error.code == ErrorCode.AUDIO_TOO_SHORT


def test_llm_failed(wav_file: Path) -> None:
    def fail(*_: object, **__: object) -> None:
        raise LlmFailed("invalid_output")

    out = run(wav_file, llm=fail)
    roundtrip(out.payload)
    assert out.payload.error.code == ErrorCode.LLM_FAILED
    assert out.payload.error.retryable is True
    assert out.grade_evidence  # 등급 근거는 남아 있다 (데모 표시용)
    assert out.stt_raw  # 다시 평가에 쓸 수 있다


def test_unsupported_format(tmp_path: Path, llm_ok, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    bad = tmp_path / "x.webm"
    bad.write_bytes(b"not audio")
    monkeypatch.setattr("worker.audio.shutil.which", lambda _: None)
    out = run(bad, llm=llm_ok)
    assert out.payload.error.code == ErrorCode.UNSUPPORTED_FORMAT


def test_timeout(wav_file: Path, llm_ok) -> None:  # type: ignore[no-untyped-def]
    s = get_settings().model_copy(update={"analysis_timeout_sec": -1})
    out = run(wav_file, llm=llm_ok, settings=s)
    assert out.payload.error.code == ErrorCode.TIMEOUT


def test_internal_error_hides_details(wav_file: Path) -> None:
    def crash(*_: object, **__: object) -> None:
        raise ValueError("secret transcript text")

    out = run(wav_file, llm=crash)
    assert out.payload.error.code == ErrorCode.INTERNAL
    assert "secret" not in out.payload.model_dump_json()

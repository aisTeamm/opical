"""실제 OpenAI(·Azure) 호출 — 기본 실행에서 제외. 실행: uv run pytest -m external"""

from pathlib import Path

import pytest

from ai_schemas import CallbackPayload
from core.config import get_settings
from core.model_catalog import load_catalog
from tests.conftest import CONTEXT, QUESTION
from worker.analysis import _azure, analyze
from worker.stt.openai_stt import transcribe

pytestmark = pytest.mark.external

SAMPLE = Path(__file__).parents[1] / "samples" / "sample_en.wav"


def need(*keys: str) -> None:
    s = get_settings()
    missing = [k for k in keys if not getattr(s, k)]
    if missing:
        pytest.skip(f".env에 {', '.join(missing)} 필요")


@pytest.mark.parametrize("model_id", [m.id for m in load_catalog().stt])
def test_openai_stt_models(model_id: str) -> None:
    need("openai_api_key")
    r = transcribe(SAMPLE, load_catalog().get("stt", model_id), get_settings())
    assert "hiking" in r.text.lower()
    assert r.engine == f"openai:{model_id}"


def test_full_analysis_without_azure() -> None:
    need("openai_api_key")
    out = analyze(SAMPLE, QUESTION, CONTEXT, job_id="external-test")
    p = CallbackPayload.model_validate_json(out.payload.model_dump_json())
    # sample_en.wav는 약 8초라 AUDIO_TOO_SHORT도 정상 동작으로 본다
    assert p.status == "done" or p.error.code.value == "AUDIO_TOO_SHORT", p.error


def test_azure_recognizes_sample() -> None:
    need("azure_speech_key")
    r = _azure(SAMPLE, get_settings(), 60)
    assert "hiking" in r.text.lower()
    assert {"AccuracyScore", "FluencyScore"} <= set(r.scores)

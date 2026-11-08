"""실제 Azure·OpenAI 호출 — 기본 실행에서 제외. 실행: uv run pytest -m external"""

from pathlib import Path

import pytest

from ai_schemas import CallbackPayload
from core.config import get_settings
from tests.conftest import CONTEXT, QUESTION
from worker.analysis import _azure, analyze
from worker.stt.whisper import transcribe

pytestmark = pytest.mark.external

SAMPLE = Path(__file__).parents[1] / "samples" / "sample_en.wav"


def need(*keys: str) -> None:
    s = get_settings()
    missing = [k for k in keys if not getattr(s, k)]
    if missing:
        pytest.skip(f".env에 {', '.join(missing)} 필요")


def test_azure_recognizes_sample() -> None:
    need("azure_speech_key")
    r = _azure(SAMPLE, get_settings(), 60)
    assert "hiking" in r.text.lower()
    assert {"AccuracyScore", "FluencyScore"} <= set(r.scores)  # 리전이 발음 평가를 지원하는지 (R3)


def test_whisper_recognizes_sample() -> None:
    need("openai_api_key")
    r = transcribe(SAMPLE, get_settings())
    assert r.words and r.engine == "whisper"


def test_full_analysis_contract() -> None:
    need("azure_speech_key", "openai_api_key")
    out = analyze(SAMPLE, QUESTION, CONTEXT, job_id="external-test")
    p = CallbackPayload.model_validate_json(out.payload.model_dump_json())
    assert p.status == "done", p.error
    assert p.result.pronunciation is not None
    assert p.result.model_answer.text

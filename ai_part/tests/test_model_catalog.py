from pathlib import Path

import pytest

from core.config import get_settings
from core.model_catalog import load_catalog


def test_catalog_loads_and_defaults_are_listed() -> None:
    c = load_catalog()
    assert c.stt and c.llm
    c.check_defaults(get_settings())


def test_get_by_kind() -> None:
    c = load_catalog()
    assert c.get("stt", "whisper-1").word_timestamps is True
    assert c.get("stt", "gpt-4o-mini-transcribe").word_timestamps is False
    assert c.get("llm", "gpt-5-mini").reasoning_effort == "low"
    assert c.get("llm", "whisper-1") is None  # 종류가 다르면 없음
    assert c.get("llm", "gpt-99") is None


def test_default_outside_catalog_is_rejected() -> None:
    s = get_settings().model_copy(update={"openai_feedback_model": "gpt-99"})
    with pytest.raises(ValueError, match="gpt-99"):
        load_catalog().check_defaults(s)


def test_duplicate_ids_rejected(tmp_path: Path) -> None:
    p = tmp_path / "m.yaml"
    p.write_text("stt:\n  - {id: a, label: A}\n  - {id: a, label: B}\nllm: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate"):
        load_catalog(p)

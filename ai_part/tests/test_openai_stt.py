from pathlib import Path
from types import SimpleNamespace

import pytest

from core.config import get_settings
from core.model_catalog import load_catalog
from worker.stt.openai_stt import parse, transcribe
from worker.stt.raw import InvalidSttRaw, from_raw, from_sample, to_raw

CATALOG = load_catalog()
VERBOSE = {
    "text": " Um, I like hiking. ",
    "words": [
        {"word": "Um", "start": 0.0, "end": 0.3},
        {"word": "I", "start": 0.5, "end": 0.6},
    ],
}


class FakeClient:
    def __init__(self, data: dict) -> None:
        self.calls: list[dict] = []
        self.audio = SimpleNamespace(
            transcriptions=SimpleNamespace(create=self._create)
        )
        self.data = data

    def _create(self, **kw: object) -> object:
        self.calls.append(kw)
        return SimpleNamespace(model_dump=lambda: self.data)


def test_json_format_for_models_without_timestamps(tmp_path: Path) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"x")
    c = FakeClient({"text": "Hello there."})
    r = transcribe(wav, CATALOG.get("stt", "gpt-4o-mini-transcribe"), get_settings(), c)
    call = c.calls[0]
    assert call["response_format"] == "json"
    assert "timestamp_granularities" not in call
    assert call["language"] == "en" and call["prompt"] == get_settings().stt_prompt
    assert r.engine == "openai:gpt-4o-mini-transcribe"
    assert r.text == "Hello there." and r.words == [] and r.scores == {}


def test_word_timestamps_for_whisper(tmp_path: Path) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"x")
    c = FakeClient(VERBOSE)
    r = transcribe(wav, CATALOG.get("stt", "whisper-1"), get_settings(), c)
    assert c.calls[0]["response_format"] == "verbose_json"
    assert c.calls[0]["timestamp_granularities"] == ["word"]
    assert r.text == "Um, I like hiking."
    assert (r.words[1].w, r.words[1].start_ms, r.words[1].end_ms) == ("I", 500, 600)


def test_raw_roundtrip_openai() -> None:
    stt = parse(VERBOSE, "whisper-1")
    raw = to_raw(stt)
    assert raw == {"engine": "openai:whisper-1", "data": VERBOSE}
    again = from_raw(raw, CATALOG)
    assert (again.text, again.words, again.engine) == (stt.text, stt.words, stt.engine)


def test_raw_roundtrip_azure() -> None:
    words = [{"Word": "hi", "Offset": 0, "Duration": 10_000}]
    seg = {"NBest": [{"Display": "Hi.", "Words": words}]}
    raw = {"engine": "azure", "data": [seg]}
    stt = from_raw(raw, CATALOG)
    assert stt.engine == "azure" and stt.text == "Hi."
    assert to_raw(stt) == raw


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "text",
        {"engine": "openai:gpt-99", "data": {}},  # 목록 밖 모델
        {"engine": "azure", "data": {}},  # 형식 오류
        {"engine": "google", "data": {}},
    ],
)
def test_invalid_raw(raw: object) -> None:
    with pytest.raises(InvalidSttRaw):
        from_raw(raw, CATALOG)


def test_legacy_sample_azure_raw() -> None:
    assert from_sample({"azure_raw": [{"a": 1}]}) == {"engine": "azure", "data": [{"a": 1}]}
    assert from_sample({"stt_raw": {"engine": "openai:whisper-1", "data": {}}})["engine"] == (
        "openai:whisper-1"
    )
    assert from_sample({}) is None

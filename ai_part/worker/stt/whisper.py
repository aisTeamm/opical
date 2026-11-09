"""Azure 실패 시 whisper-1 예비 STT → 발음 점수 없음 (PRD F07)."""

from pathlib import Path
from typing import Any

from core.config import Settings
from worker.metrics.types import Word
from worker.stt.azure import SttResult


def transcribe(wav_path: Path, s: Settings, client: Any = None) -> SttResult:
    if client is None:
        from openai import OpenAI

        client = OpenAI(api_key=s.openai_api_key, timeout=s.llm_timeout_sec, max_retries=0)
    with open(wav_path, "rb") as f:
        r = client.audio.transcriptions.create(
            model=s.openai_stt_model,
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["word"],
        )
    words = [
        Word(w=w.word, start_ms=round(w.start * 1000), end_ms=round(w.end * 1000))
        for w in (r.words or [])
    ]
    return SttResult(text=r.text.strip(), words=words, scores={}, raw=[], engine="whisper")

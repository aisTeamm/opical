"""OpenAI 받아쓰기 (모델은 core/models.yaml). 발음 점수는 없다.

단어 시각은 word_timestamps 모델(whisper-1)만 요청한다. 시간 지표는 VAD로 계산하므로 없어도 된다.
"""

from pathlib import Path
from typing import Any

from core.config import Settings
from core.model_catalog import ModelOption
from worker.metrics.types import Word
from worker.stt.azure import SttResult


def transcribe(wav_path: Path, model: ModelOption, s: Settings, client: Any = None) -> SttResult:
    if client is None:
        from openai import OpenAI

        client = OpenAI(api_key=s.openai_api_key, timeout=s.llm_timeout_sec, max_retries=0)
    kw: dict[str, Any] = {"model": model.id, "language": "en", "prompt": s.stt_prompt}
    if model.word_timestamps:
        kw |= {"response_format": "verbose_json", "timestamp_granularities": ["word"]}
    else:
        kw["response_format"] = "json"
    with open(wav_path, "rb") as f:
        r = client.audio.transcriptions.create(file=f, **kw)
    data = r.model_dump() if hasattr(r, "model_dump") else dict(r)
    return parse(data, model.id)


def parse(data: dict[str, Any], model_id: str) -> SttResult:
    """transcription 응답 dict → SttResult. 재사용(stt_raw) 시에도 같은 함수로 읽는다."""
    words = [
        Word(w=w["word"], start_ms=round(w["start"] * 1000), end_ms=round(w["end"] * 1000))
        for w in data.get("words") or []
    ]
    return SttResult(
        text=(data.get("text") or "").strip(),
        words=words,
        scores={},
        raw=[data],
        engine=f"openai:{model_id}",
    )

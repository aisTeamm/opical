"""데모 화면용 모델 목록: core/models.yaml ∩ OpenAI 계정에서 쓸 수 있는 모델."""

import logging
import threading
import time
from typing import Any

from core.config import Settings
from core.model_catalog import load_catalog

log = logging.getLogger(__name__)

CACHE_SEC = 600

_lock = threading.Lock()
_cache: tuple[float, set[str] | None] | None = None


def _fetch_ids(s: Settings) -> set[str] | None:
    if not s.openai_api_key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=s.openai_api_key, timeout=10, max_retries=0)
        return {m.id for m in client.models.list()}
    except Exception as e:
        log.warning("openai models.list failed: %s", type(e).__name__)
        return None


def available_ids(s: Settings) -> set[str] | None:
    """계정에서 쓸 수 있는 모델 id. 조회 실패면 None (10분 캐시, 실패도 캐시)."""
    global _cache
    with _lock:
        if _cache and time.monotonic() - _cache[0] < CACHE_SEC:
            return _cache[1]
        ids = _fetch_ids(s)
        _cache = (time.monotonic(), ids)
        return ids


def clear_cache() -> None:
    global _cache
    with _lock:
        _cache = None


def models_view(s: Settings) -> dict[str, Any]:
    catalog = load_catalog()
    ids = available_ids(s)

    def item(m: Any) -> dict[str, Any]:
        out = {"id": m.id, "label": m.label, "description": m.description}
        out["available"] = None if ids is None else m.id in ids
        return out

    return {
        "verified": ids is not None,
        "pronunciation_enabled": s.azure_enabled,
        "defaults": {"stt": s.openai_stt_model, "llm": s.openai_feedback_model},
        "stt": [item(m) | {"word_timestamps": m.word_timestamps} for m in catalog.stt],
        "llm": [item(m) for m in catalog.llm],
    }

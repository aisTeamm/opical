"""받아쓰기 원본(stt_raw) 저장·재사용 (절대 규칙 6).

형식: {"engine": "azure" | "openai:<model>", "data": Azure 세그먼트 목록 | OpenAI 응답 dict}
"""

from typing import Any

from core.model_catalog import Catalog
from worker.stt import openai_stt
from worker.stt.azure import SttResult, parse_segments


class InvalidSttRaw(ValueError):
    pass


def to_raw(stt: SttResult) -> dict[str, Any]:
    if stt.engine == "azure":
        return {"engine": "azure", "data": stt.raw}
    return {"engine": stt.engine, "data": stt.raw[0] if stt.raw else {}}


def from_raw(raw: Any, catalog: Catalog) -> SttResult:
    if not isinstance(raw, dict):
        raise InvalidSttRaw("not an object")
    engine, data = raw.get("engine"), raw.get("data")
    if engine == "azure" and isinstance(data, list):
        return parse_segments(data)
    if isinstance(engine, str) and engine.startswith("openai:") and isinstance(data, dict):
        model_id = engine.removeprefix("openai:")
        if catalog.get("stt", model_id) is None:
            raise InvalidSttRaw("unknown stt model")
        return openai_stt.parse(data, model_id)
    raise InvalidSttRaw("unsupported engine or data")


def from_sample(sample: dict[str, Any]) -> dict[str, Any] | None:
    """샘플 JSON의 stt_raw. 001 형식(azure_raw 세그먼트 목록)도 읽는다."""
    if sample.get("stt_raw"):
        return sample["stt_raw"]
    if sample.get("azure_raw"):
        return {"engine": "azure", "data": sample["azure_raw"]}
    return None

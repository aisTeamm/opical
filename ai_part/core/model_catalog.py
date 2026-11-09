"""모델 후보 목록 (core/models.yaml). 목록 밖 모델은 쓰지 않는다."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel

from core.config import Settings

CATALOG_PATH = Path(__file__).with_name("models.yaml")

Kind = Literal["stt", "llm"]


class ModelOption(BaseModel):
    id: str
    label: str
    description: str = ""
    word_timestamps: bool = False  # stt 전용
    reasoning_effort: str | None = None  # llm 전용


class Catalog(BaseModel):
    stt: list[ModelOption]
    llm: list[ModelOption]

    def get(self, kind: Kind, model_id: str) -> ModelOption | None:
        return next((m for m in getattr(self, kind) if m.id == model_id), None)

    def check_defaults(self, s: Settings) -> None:
        """Settings의 기본·예비 모델이 목록 안에 있는지 확인한다."""
        for kind, model_id in (
            ("stt", s.openai_stt_model),
            ("stt", s.openai_stt_fallback_model),
            ("llm", s.openai_feedback_model),
        ):
            if self.get(kind, model_id) is None:  # type: ignore[arg-type]
                raise ValueError(f"{kind} model '{model_id}' is not in {CATALOG_PATH.name}")


@lru_cache
def load_catalog(path: Path = CATALOG_PATH) -> Catalog:
    catalog = Catalog.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))
    for kind in ("stt", "llm"):
        ids = [m.id for m in getattr(catalog, kind)]
        if len(ids) != len(set(ids)):
            raise ValueError(f"duplicate {kind} model id in {path.name}")
    return catalog

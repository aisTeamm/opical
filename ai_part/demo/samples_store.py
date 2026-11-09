"""데모 질문·샘플 파일 접근 (demo/questions.json, demo/samples/<id>.json|.wav)."""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from ai_schemas import Question

DEMO_DIR = Path(__file__).parent
SAMPLES_DIR = DEMO_DIR / "samples"


@lru_cache
def questions() -> dict[str, Question]:
    data = json.loads((DEMO_DIR / "questions.json").read_text(encoding="utf-8"))
    return {q["id"]: Question.model_validate(q) for q in data}


def sample_ids() -> list[str]:
    return sorted(p.stem for p in SAMPLES_DIR.glob("*.json"))


def load_sample(sample_id: str) -> dict[str, Any] | None:
    path = SAMPLES_DIR / f"{sample_id}.json"
    if not sample_id.replace("_", "").replace("-", "").isalnum() or not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save_sample(sample_id: str, data: dict[str, Any]) -> Path:
    SAMPLES_DIR.mkdir(exist_ok=True)
    path = SAMPLES_DIR / f"{sample_id}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path

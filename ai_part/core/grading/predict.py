"""rule_v1 예상 등급 (절대 규칙 2·3): LLM 출력과 문법 정보는 입력에 없다."""

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml

from ai_schemas import OpicLevel

RULES_PATH = Path(__file__).with_name("grade_rules.yaml")

# grade_rules.yaml 키 → (GradeFeatures 필드, 비교 방향)
CRITERIA: dict[str, tuple[str, Literal["min", "max"]]] = {
    "wpm_min": ("wpm", "min"),
    "filler_per_min_max": ("filler_per_min", "max"),
    "hesitation_max": ("hesitation_count", "max"),
    "mattr_min": ("mattr", "min"),
    "fluency_min": ("fluency", "min"),
    "duration_sec_min": ("duration_sec", "min"),
}


@dataclass(frozen=True, slots=True)
class GradeFeatures:
    wpm: float
    filler_per_min: float
    hesitation_count: int
    mattr: float
    fluency: float | None  # 예비 STT면 None → 해당 기준은 판정 불가
    duration_sec: float


@dataclass(frozen=True, slots=True)
class Evidence:
    metric: str
    actual: float | None
    threshold: float
    op: Literal["min", "max"]
    passed: bool | None  # None = 판정 불가, 충족 비율 계산에서 제외


@dataclass(frozen=True, slots=True)
class GradePrediction:
    level: OpicLevel
    predictor: str
    evidence: list[Evidence]


@lru_cache
def load_rules(path: Path = RULES_PATH) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _evaluate(f: GradeFeatures, criteria: dict[str, float]) -> list[Evidence]:
    out = []
    for key, threshold in criteria.items():
        field, op = CRITERIA[key]
        actual = getattr(f, field)
        if actual is None:
            passed = None
        else:
            passed = actual >= threshold if op == "min" else actual <= threshold
        out.append(Evidence(field, actual, threshold, op, passed))
    return out


def predict_level(f: GradeFeatures, rules: dict[str, Any] | None = None) -> GradePrediction:
    """높은 등급부터, 판정 가능한 기준 중 충족 비율이 pass_ratio 이상인 첫 등급. 없으면 IL."""
    rules = rules or load_rules()
    grades: dict[str, dict[str, float]] = rules["grades"]
    for name, criteria in reversed(grades.items()):
        evidence = _evaluate(f, criteria)
        judged = [e.passed for e in evidence if e.passed is not None]
        if judged and sum(judged) / len(judged) >= rules["pass_ratio"]:
            return GradePrediction(OpicLevel(name), rules["version"], evidence)
    lowest = next(iter(grades.values()))
    return GradePrediction(OpicLevel.IL, rules["version"], _evaluate(f, lowest))


def next_level(level: OpicLevel) -> OpicLevel:
    """한 단계 위 등급 (최대 AL) — 모범 답안 수준 결정용."""
    order = list(OpicLevel)
    return order[min(order.index(level) + 1, len(order) - 1)]

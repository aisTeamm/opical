from dataclasses import replace

import pytest

from ai_schemas import OpicLevel
from core.grading.predict import GradeFeatures, load_rules, next_level, predict_level

RULES = load_rules()


def feats(**kw: float | None) -> GradeFeatures:
    base: dict[str, float | None] = dict(
        wpm=0.0, filler_per_min=99.0, hesitation_count=99, mattr=0.0, fluency=0.0, duration_sec=0.0
    )
    base.update(kw)
    return GradeFeatures(**base)  # type: ignore[arg-type]


def at_grade(name: str) -> GradeFeatures:
    """해당 등급 기준을 정확히 모두 충족하는 지표."""
    g = RULES["grades"][name]
    return feats(
        wpm=g["wpm_min"],
        filler_per_min=g["filler_per_min_max"],
        hesitation_count=g["hesitation_max"],
        mattr=g["mattr_min"],
        fluency=g["fluency_min"],
        duration_sec=g["duration_sec_min"],
    )


@pytest.mark.parametrize("name", ["IM1", "IM2", "IM3", "IH", "AL"])
def test_exact_thresholds_reach_grade(name: str) -> None:
    assert predict_level(at_grade(name)).level == OpicLevel(name)


def test_below_im1_is_il() -> None:
    p = predict_level(feats())
    assert p.level == OpicLevel.IL
    assert {e.metric for e in p.evidence} == {
        "wpm", "filler_per_min", "hesitation_count", "mattr", "fluency", "duration_sec"
    }
    assert all(e.passed is False for e in p.evidence)


def test_pass_ratio_allows_one_miss_of_six() -> None:
    # 6개 중 5개 충족 = 0.83 ≥ 0.7 → 그 등급
    assert predict_level(_replace(at_grade("IH"), wpm=0.0)).level == OpicLevel.IH


def test_pass_ratio_two_misses_drops_grade() -> None:
    # 6개 중 4개 = 0.67 < 0.7 → IH 탈락, IM3 기준은 충족
    f = _replace(at_grade("IH"), wpm=RULES["grades"]["IM3"]["wpm_min"], duration_sec=60)
    assert predict_level(f).level == OpicLevel.IM3


def test_missing_fluency_is_excluded_from_ratio() -> None:
    # fluency None + 나머지 5개 중 4개 충족 = 0.8 → AL 유지
    f = _replace(at_grade("AL"), fluency=None, wpm=0.0)
    p = predict_level(f)
    assert p.level == OpicLevel.AL
    fl = next(e for e in p.evidence if e.metric == "fluency")
    assert fl.passed is None and fl.actual is None


def test_predictor_version_and_determinism() -> None:
    f = at_grade("IM2")
    assert predict_level(f) == predict_level(f)
    assert predict_level(f).predictor == "rule_v1"


def test_next_level_caps_at_al() -> None:
    assert next_level(OpicLevel.IL) == OpicLevel.IM1
    assert next_level(OpicLevel.IM3) == OpicLevel.IH
    assert next_level(OpicLevel.AL) == OpicLevel.AL


def _replace(f: GradeFeatures, **kw: float | None) -> GradeFeatures:
    return replace(f, **kw)  # type: ignore[arg-type]

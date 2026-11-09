"""받아쓴 단어 + 시간 정보 → 계약 지표(ai_schemas.Metrics) / 등급 규칙 입력(GradeFeatures).

단어 수·필러는 텍스트에서, 시간 값은 SpeechTiming(VAD 또는 단어 시각)에서 계산한다.
"""

from ai_schemas import Metrics
from core.config import Settings
from core.grading.predict import GradeFeatures
from worker.metrics.mattr import moving_average_ttr
from worker.metrics.timing import SpeechTiming


def _per_min(count: int, span_sec: float) -> float:
    return round(count / (span_sec / 60), 2) if span_sec > 0 else 0.0


def contract_metrics(tokens: list[str], t: SpeechTiming, s: Settings) -> Metrics:
    fillers = set(s.filler_words)
    content = [w for w in tokens if w not in fillers]
    return Metrics(
        duration_sec=round(t.span_sec, 2),
        word_count=len(tokens),
        wpm=_per_min(len(content), t.span_sec),
        pause_ratio=t.pause_ratio,
        long_pause_count=t.count_gaps(s.long_pause_sec),
        filler_count=len(tokens) - len(content),
    )


def grade_features(
    tokens: list[str], t: SpeechTiming, fluency: float | None, s: Settings
) -> GradeFeatures:
    fillers = set(s.filler_words)
    content = [w for w in tokens if w not in fillers]
    return GradeFeatures(
        wpm=_per_min(len(content), t.span_sec),
        filler_per_min=_per_min(len(tokens) - len(content), t.span_sec),
        hesitation_count=t.count_gaps(s.hesitation_gap_sec),
        mattr=moving_average_ttr(content, s.mattr_window),
        fluency=fluency,
        duration_sec=round(t.span_sec, 2),
    )

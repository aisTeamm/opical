"""단어 목록 → 계약 지표(ai_schemas.Metrics) / 등급 규칙 입력(GradeFeatures)."""

from ai_schemas import Metrics
from core.config import Settings
from core.grading.predict import GradeFeatures
from worker.metrics.filler import count_fillers, is_filler, normalize
from worker.metrics.hesitation import count_hesitations
from worker.metrics.mattr import moving_average_ttr
from worker.metrics.pause import pause_ratio, speech_span_sec
from worker.metrics.types import Word
from worker.metrics.wpm import words_per_minute


def contract_metrics(words: list[Word], s: Settings) -> Metrics:
    span = speech_span_sec(words)
    fillers = set(s.filler_words)
    return Metrics(
        duration_sec=round(span, 2),
        word_count=len(words),
        wpm=words_per_minute(words, span, fillers),
        pause_ratio=pause_ratio(words),
        long_pause_count=count_hesitations(words, s.long_pause_sec),
        filler_count=count_fillers(words, fillers),
    )


def grade_features(words: list[Word], fluency: float | None, s: Settings) -> GradeFeatures:
    span = speech_span_sec(words)
    fillers = set(s.filler_words)
    filler_count = count_fillers(words, fillers)
    tokens = [normalize(w.w) for w in words if not is_filler(w.w, fillers)]
    return GradeFeatures(
        wpm=words_per_minute(words, span, fillers),
        filler_per_min=round(filler_count / (span / 60), 2) if span > 0 else 0.0,
        hesitation_count=count_hesitations(words, s.hesitation_gap_sec),
        mattr=moving_average_ttr(tokens, s.mattr_window),
        fluency=fluency,
        duration_sec=round(span, 2),
    )

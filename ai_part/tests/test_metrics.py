from core.config import get_settings
from worker.metrics.hesitation import count_hesitations
from worker.metrics.mattr import moving_average_ttr
from worker.metrics.summary import contract_metrics, grade_features
from worker.metrics.text import tokenize
from worker.metrics.timing import SpeechTiming, from_segments, from_words
from worker.metrics.types import Word
from worker.metrics.wpm import words_per_minute

WORDS = [
    Word("I", 0, 200),
    Word("um", 300, 500),
    Word("usually", 600, 1000),
    Word("go", 4200, 4400),  # 직전 단어와 3.2초 공백
    Word("hiking.", 4500, 5000),
]

# opical 원본 함수 (단어 시각 기반) — 이식 호환용으로 유지


def test_wpm_excludes_fillers() -> None:
    assert words_per_minute(WORDS, speech_sec=30, fillers={"um", "uh"}) == 8.0


def test_wpm_zero_speech() -> None:
    assert words_per_minute(WORDS, speech_sec=0, fillers=set()) == 0.0


def test_hesitation_uses_setting() -> None:
    assert count_hesitations(WORDS, gap_sec=get_settings().hesitation_gap_sec) == 1
    assert count_hesitations(WORDS, gap_sec=5.0) == 0


# 텍스트


def test_tokenize() -> None:
    assert tokenize("Um, I'm 20 years old. It's FUN!") == [
        "um", "i'm", "years", "old", "it's", "fun"
    ]
    assert tokenize("") == []


# MATTR


def test_mattr_short_text_is_plain_ttr() -> None:
    assert moving_average_ttr(["a", "b", "a", "c"], window=25) == 0.75


def test_mattr_moving_window() -> None:
    # 창 2: (a,b)=1.0 (b,b)=0.5 (b,c)=1.0 → 평균 0.8333
    assert moving_average_ttr(["a", "b", "b", "c"], window=2) == 0.8333


def test_mattr_empty() -> None:
    assert moving_average_ttr([], window=25) == 0.0


# 시간 정보


def test_timing_from_segments() -> None:
    t = from_segments([(1000, 3000), (5500, 6000), (6200, 7000)])
    assert t.span_sec == 6.0
    assert t.speech_sec == 3.3
    assert t.gaps_sec == (2.5, 0.2)
    assert t.count_gaps(2.0) == 1
    assert t.pause_ratio == 0.45  # (6.0 − 3.3) / 6.0


def test_timing_from_words_matches_segments() -> None:
    t = from_words(WORDS)
    assert t.span_sec == 5.0
    assert t.count_gaps(3.0) == 1


def test_timing_empty_and_overlap() -> None:
    assert from_segments([]) == SpeechTiming(0.0, 0.0, ())
    assert from_segments([]).pause_ratio == 0.0
    assert from_segments([(0, 1000), (0, 1000)]).pause_ratio == 0.0  # 겹침 → 0 아래로 안 내려감


# 지표 요약

TOKENS = tokenize("I um usually go hiking.")
TIMING = from_words(WORDS)


def test_contract_metrics() -> None:
    m = contract_metrics(TOKENS, TIMING, get_settings())
    assert m.duration_sec == 5.0
    assert m.word_count == 5  # 필러 포함
    assert m.wpm == 48.0  # 필러 제외 4단어 / (5초/60)
    assert m.pause_ratio == 0.7  # 말한 시간 1.5초
    assert m.long_pause_count == 1
    assert m.filler_count == 1


def test_contract_metrics_empty() -> None:
    m = contract_metrics([], from_segments([]), get_settings())
    assert (m.duration_sec, m.word_count, m.wpm, m.pause_ratio) == (0.0, 0, 0.0, 0.0)


def test_long_pause_threshold_differs_from_hesitation() -> None:
    # 2.5초 침묵: 계약 긴 침묵(2초)에는 걸리고 등급용 머뭇거림(3초)에는 안 걸림
    t = from_segments([(0, 500), (3000, 3500)])
    s = get_settings()
    assert contract_metrics(["a", "b"], t, s).long_pause_count == 1
    assert grade_features(["a", "b"], t, None, s).hesitation_count == 0


def test_grade_features() -> None:
    f = grade_features(TOKENS, TIMING, 70.0, get_settings())
    assert f.wpm == 48.0
    assert f.filler_per_min == 12.0
    assert f.hesitation_count == 1
    assert f.mattr == 1.0  # 필러 제외 4단어 모두 다름
    assert f.fluency == 70.0
    assert f.duration_sec == 5.0

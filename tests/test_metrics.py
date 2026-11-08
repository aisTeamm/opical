from core.config import get_settings
from worker.metrics.filler import count_fillers
from worker.metrics.hesitation import count_hesitations
from worker.metrics.mattr import moving_average_ttr
from worker.metrics.pause import pause_ratio, speech_span_sec
from worker.metrics.summary import contract_metrics, grade_features
from worker.metrics.types import Word
from worker.metrics.wpm import words_per_minute

FILLERS = {"um", "uh"}

WORDS = [
    Word("I", 0, 200),
    Word("um", 300, 500),
    Word("usually", 600, 1000),
    Word("go", 4200, 4400),  # 직전 단어와 3.2초 공백 → 머뭇거림·긴 침묵 1회
    Word("hiking.", 4500, 5000),
]


def test_wpm_excludes_fillers() -> None:
    # 필러 제외 4단어 / 0.5분 = 8 WPM
    assert words_per_minute(WORDS, speech_sec=30, fillers=FILLERS) == 8.0


def test_wpm_zero_speech() -> None:
    assert words_per_minute(WORDS, speech_sec=0, fillers=set()) == 0.0


def test_hesitation_uses_setting() -> None:
    assert count_hesitations(WORDS, gap_sec=get_settings().hesitation_gap_sec) == 1
    assert count_hesitations(WORDS, gap_sec=5.0) == 0


def test_count_fillers_normalizes_case_and_punctuation() -> None:
    words = [Word("Um,", 0, 1), Word("UH.", 1, 2), Word("umbrella", 2, 3)]
    assert count_fillers(words, FILLERS) == 2


def test_mattr_short_text_is_plain_ttr() -> None:
    assert moving_average_ttr(["a", "b", "a", "c"], window=25) == 0.75


def test_mattr_moving_window() -> None:
    # 창 2: (a,b)=1.0 (b,b)=0.5 (b,c)=1.0 → 평균 0.8333
    assert moving_average_ttr(["a", "b", "b", "c"], window=2) == 0.8333


def test_mattr_empty() -> None:
    assert moving_average_ttr([], window=25) == 0.0


def test_speech_span_and_pause_ratio() -> None:
    assert speech_span_sec(WORDS) == 5.0
    # 말한 시간 합 = 0.2+0.2+0.4+0.2+0.5 = 1.5초 → 침묵 3.5 / 5.0 = 0.7
    assert pause_ratio(WORDS) == 0.7


def test_pause_ratio_edge_cases() -> None:
    assert pause_ratio([]) == 0.0
    assert pause_ratio([Word("a", 100, 100)]) == 0.0
    # 겹치는 단어 시각 → 0 아래로 내려가지 않음
    assert pause_ratio([Word("a", 0, 1000), Word("b", 0, 1000)]) == 0.0


def test_contract_metrics() -> None:
    m = contract_metrics(WORDS, get_settings())
    assert m.duration_sec == 5.0
    assert m.word_count == 5  # 필러 포함
    assert m.wpm == 48.0  # 필러 제외 4단어 / (5초/60)
    assert m.pause_ratio == 0.7
    assert m.long_pause_count == 1  # 2초 기준
    assert m.filler_count == 1


def test_contract_metrics_empty() -> None:
    m = contract_metrics([], get_settings())
    assert (m.duration_sec, m.word_count, m.wpm, m.pause_ratio) == (0.0, 0, 0.0, 0.0)


def test_long_pause_threshold_differs_from_hesitation() -> None:
    # 2.5초 공백: 계약 긴 침묵(2초)에는 걸리고 등급용 머뭇거림(3초)에는 안 걸림
    words = [Word("a", 0, 500), Word("b", 3000, 3500)]
    s = get_settings()
    assert contract_metrics(words, s).long_pause_count == 1
    assert grade_features(words, None, s).hesitation_count == 0


def test_grade_features() -> None:
    f = grade_features(WORDS, 70.0, get_settings())
    assert f.wpm == 48.0
    assert f.filler_per_min == 12.0  # 1개 / (5초/60)
    assert f.hesitation_count == 1
    assert f.mattr == 1.0  # 필러 제외 4단어 모두 다름
    assert f.fluency == 70.0
    assert f.duration_sec == 5.0

from core.config import get_settings
from core.enums import Grade, JobStatus
from worker.metrics.hesitation import count_hesitations
from worker.metrics.types import Word
from worker.metrics.wpm import words_per_minute

WORDS = [
    Word("I", 0, 200),
    Word("um", 300, 500),
    Word("usually", 600, 1000),
    Word("go", 4200, 4400),  # 직전 단어와 3.2초 공백 → 머뭇거림 1회
    Word("hiking.", 4500, 5000),
]


def test_wpm_excludes_fillers() -> None:
    # 필러 제외 4단어 / 0.5분 = 8 WPM
    assert words_per_minute(WORDS, speech_sec=30, fillers={"um", "uh"}) == 8.0


def test_wpm_zero_speech() -> None:
    assert words_per_minute(WORDS, speech_sec=0, fillers=set()) == 0.0


def test_hesitation_uses_setting() -> None:
    assert count_hesitations(WORDS, gap_sec=get_settings().hesitation_gap_sec) == 1
    assert count_hesitations(WORDS, gap_sec=5.0) == 0


def test_enum_contracts() -> None:
    assert [s.value for s in JobStatus] == [
        "pending_upload",
        "queued",
        "processing",
        "succeeded",
        "partial",
        "failed",
    ]
    assert Grade.IH.rank > Grade.IM3.rank

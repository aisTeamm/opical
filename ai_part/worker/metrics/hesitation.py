from worker.metrics.types import Word


def count_hesitations(words: list[Word], gap_sec: float) -> int:
    """연속한 두 단어 사이 공백이 gap_sec 이상인 횟수 (기준값은 Settings.hesitation_gap_sec)."""
    gap_ms = gap_sec * 1000
    return sum(1 for a, b in zip(words, words[1:], strict=False) if b.start_ms - a.end_ms >= gap_ms)

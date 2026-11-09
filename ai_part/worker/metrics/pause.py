from worker.metrics.types import Word


def speech_span_sec(words: list[Word]) -> float:
    """첫 단어 시작 ~ 마지막 단어 끝 (앞뒤 무음 제외). 단어가 없으면 0."""
    if not words:
        return 0.0
    return (words[-1].end_ms - words[0].start_ms) / 1000


def pause_ratio(words: list[Word]) -> float:
    """(발화 구간 − 단어 길이 합) ÷ 발화 구간, [0, 1]로 자른다. 발화 구간이 0이면 0."""
    span = speech_span_sec(words)
    if span <= 0:
        return 0.0
    spoken = sum(w.end_ms - w.start_ms for w in words) / 1000
    return round(min(max((span - spoken) / span, 0.0), 1.0), 4)

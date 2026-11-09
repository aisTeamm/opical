from worker.metrics.types import Word


def words_per_minute(words: list[Word], speech_sec: float, fillers: set[str]) -> float:
    """필러를 뺀 단어 수 ÷ 발화 시간(분). 발화 시간이 0이면 0."""
    if speech_sec <= 0:
        return 0.0
    count = sum(1 for w in words if w.w.lower().strip(".,!?") not in fillers)
    return round(count / (speech_sec / 60), 2)

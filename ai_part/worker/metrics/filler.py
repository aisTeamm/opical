from collections.abc import Iterable

from worker.metrics.types import Word

_PUNCT = ".,!?;:\"'"


def normalize(w: str) -> str:
    return w.lower().strip(_PUNCT)


def is_filler(w: str, fillers: Iterable[str]) -> bool:
    return normalize(w) in fillers


def count_fillers(words: list[Word], fillers: Iterable[str]) -> int:
    """설정된 필러 목록(Settings.filler_words)과 일치하는 단어 수."""
    fs = set(fillers)
    return sum(1 for w in words if is_filler(w.w, fs))

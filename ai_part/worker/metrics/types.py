from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Word:
    """정규화된 단어 시각 (answer_analyses.words 한 항목)."""

    w: str
    start_ms: int
    end_ms: int
    accuracy: float | None = None

"""말소리 구간(VAD) 또는 단어 시각 → 답변 길이·말한 시간·침묵 목록."""

from dataclasses import dataclass

from worker.metrics.types import Word
from worker.metrics.vad import Segment


@dataclass(frozen=True, slots=True)
class SpeechTiming:
    span_sec: float  # 첫 말소리 시작 ~ 마지막 말소리 끝 (앞뒤 무음 제외)
    speech_sec: float  # 말소리 구간 길이 합
    gaps_sec: tuple[float, ...]  # 이웃한 구간 사이 침묵

    @property
    def pause_ratio(self) -> float:
        if self.span_sec <= 0:
            return 0.0
        return round(min(max((self.span_sec - self.speech_sec) / self.span_sec, 0.0), 1.0), 4)

    def count_gaps(self, min_sec: float) -> int:
        return sum(1 for g in self.gaps_sec if g >= min_sec)


def from_segments(segments: list[Segment]) -> SpeechTiming:
    if not segments:
        return SpeechTiming(0.0, 0.0, ())
    segs = sorted(segments)
    gaps = tuple(max(b[0] - a[1], 0) / 1000 for a, b in zip(segs, segs[1:], strict=False))
    return SpeechTiming(
        span_sec=(segs[-1][1] - segs[0][0]) / 1000,
        speech_sec=sum(e - s for s, e in segs) / 1000,
        gaps_sec=gaps,
    )


def from_words(words: list[Word]) -> SpeechTiming:
    return from_segments([(w.start_ms, w.end_ms) for w in words])

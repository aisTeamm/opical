import numpy as np
import pytest

from core.config import get_settings
from tests.conftest import RATE, SPEECH_PARTS, synth
from worker.metrics.timing import from_segments
from worker.metrics.vad import speech_segments

TOL = 60  # ms — 30ms 프레임 경계 오차


def vad(samples: np.ndarray) -> list[tuple[int, int]]:
    s = get_settings()
    return speech_segments(
        samples, RATE,
        frame_ms=s.vad_frame_ms, margin_db=s.vad_margin_db, floor_dbfs=s.vad_floor_dbfs,
        merge_gap_ms=s.vad_merge_gap_ms, min_speech_ms=s.vad_min_speech_ms,
    )


def close(seg: tuple[int, int], start: int, end: int) -> bool:
    return abs(seg[0] - start) <= TOL and abs(seg[1] - end) <= TOL


def test_detects_bursts_and_long_pause() -> None:
    segs = vad(synth(("_", 1.0), ("s", 1.0), ("_", 2.5), ("s", 0.5), ("_", 1.0)))
    assert len(segs) == 2
    assert close(segs[0], 1000, 2000)
    assert close(segs[1], 4500, 5000)


def test_short_gap_is_merged() -> None:
    segs = vad(synth(("_", 0.5), ("s", 1.0), ("_", 0.1), ("s", 1.0), ("_", 0.5)))
    assert len(segs) == 1
    assert close(segs[0], 500, 2600)


def test_short_click_is_dropped() -> None:
    segs = vad(synth(("_", 1.0), ("s", 1.0), ("_", 1.0), ("s", 0.05), ("_", 1.0)))
    assert len(segs) == 1


def test_silence_has_no_speech() -> None:
    assert vad(synth(("_", 3.0))) == []
    assert vad(np.zeros(RATE * 2, dtype=np.float32)) == []


def test_continuous_speech_is_one_segment() -> None:
    segs = vad(synth(("s", 3.0)))
    assert len(segs) == 1 and close(segs[0], 0, 3000)


def test_too_short_input() -> None:
    assert vad(np.zeros(10, dtype=np.float32)) == []


def test_fixture_speech_timing() -> None:
    t = from_segments(vad(synth(*SPEECH_PARTS)))
    assert t.span_sec == pytest.approx(32.2, abs=0.1)
    assert len(t.gaps_sec) == 19
    assert t.count_gaps(2.0) == 1 and t.count_gaps(3.0) == 1
    assert t.speech_sec == pytest.approx(20.0, abs=0.5)

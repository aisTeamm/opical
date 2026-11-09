"""에너지 기반 말소리 구간 검출 — 받아쓰기 모델과 무관한 시간 지표의 출처.
기준값은 Settings.vad_* 에서 받는다."""

import numpy as np

Segment = tuple[int, int]  # (start_ms, end_ms)


def speech_segments(
    samples: np.ndarray,
    rate: int,
    *,
    frame_ms: int,
    margin_db: float,
    floor_dbfs: float,
    merge_gap_ms: int,
    min_speech_ms: int,
) -> list[Segment]:
    """samples: float32 [-1, 1] 모노. 말소리 구간을 시간 순으로 돌려준다."""
    n = rate * frame_ms // 1000
    if n <= 0 or len(samples) < n:
        return []
    frames = samples[: len(samples) // n * n].reshape(-1, n).astype(np.float64)
    db = 20 * np.log10(np.sqrt(np.mean(frames**2, axis=1)) + 1e-12)
    # 바닥 잡음 + margin. 쉬지 않고 말한 녹음이면 최대 음량 - margin으로 내려 잡는다
    noise, peak = float(np.percentile(db, 10)), float(np.percentile(db, 95))
    threshold = max(min(noise + margin_db, peak - margin_db), floor_dbfs)
    voiced = db > threshold

    segments: list[Segment] = []
    start = None
    for i, v in enumerate(voiced):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segments.append((start * frame_ms, i * frame_ms))
            start = None
    if start is not None:
        segments.append((start * frame_ms, len(voiced) * frame_ms))

    merged: list[Segment] = []
    for seg in segments:
        if merged and seg[0] - merged[-1][1] < merge_gap_ms:
            merged[-1] = (merged[-1][0], seg[1])
        else:
            merged.append(seg)
    return [s for s in merged if s[1] - s[0] >= min_speech_ms]

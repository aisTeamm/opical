"""convert 단계: 입력 음성 → 16kHz 모노 16bit PCM WAV (PRD F07)."""

import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np


class UnsupportedAudio(Exception):
    """디코딩·변환 불가 → ErrorCode.UNSUPPORTED_FORMAT"""


def is_wav_16k_mono(path: Path) -> bool:
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnchannels() == 1 and w.getframerate() == 16000 and w.getsampwidth() == 2
    except (wave.Error, EOFError, OSError):
        return False


def ensure_wav_16k_mono(src: Path, workdir: Path) -> Path:
    """이미 16kHz 모노 WAV면 그대로, 아니면 ffmpeg로 변환해 workdir에 만든다."""
    if src.suffix.lower() == ".wav" and is_wav_16k_mono(src):
        return src
    if not shutil.which("ffmpeg"):
        raise UnsupportedAudio("ffmpeg not found")
    dst = workdir / "converted.wav"
    r = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vn",
         "-ac", "1", "-ar", "16000", "-sample_fmt", "s16", str(dst)],
        capture_output=True,
    )
    if r.returncode != 0 or not is_wav_16k_mono(dst):
        raise UnsupportedAudio("decode failed")
    return dst


def load_pcm(path: Path) -> tuple[np.ndarray, int]:
    """16bit 모노 WAV → float32 [-1, 1] 샘플, 샘플레이트."""
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate()
        data = w.readframes(w.getnframes())
    return np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0, rate

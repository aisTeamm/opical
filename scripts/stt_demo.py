"""STT 데모: 음성 파일 하나를 Azure로 인식해서 결과를 출력한다.
사용 (ai_part/에서): uv run python -m scripts.stt_demo <audio 파일>

- .wav가 아니면 ffmpeg로 16kHz 모노 WAV로 변환한다 (ffmpeg 필요).
- Azure 원본 응답은 <파일명>.azure.json으로 저장한다.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from core.config import get_settings
from worker.stt.azure import recognize


def to_wav(src: Path) -> Path:
    if src.suffix.lower() == ".wav":
        return src
    if not shutil.which("ffmpeg"):
        raise SystemExit("wav가 아닌 파일은 ffmpeg가 필요합니다")
    dst = Path(tempfile.mkdtemp()) / f"{src.stem}.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
         "-ac", "1", "-ar", "16000", str(dst)],
        check=True,
    )
    return dst


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    s = get_settings()
    if not s.azure_speech_key:
        raise SystemExit("AZURE_SPEECH_KEY 가 설정되지 않았습니다 (.env 확인)")

    src = Path(sys.argv[1])
    result = recognize(
        str(to_wav(src)), s.azure_speech_key, s.azure_speech_region, s.azure_speech_language
    )

    print(f"\n[텍스트]\n{result.text}\n")
    print("[발음 평가]")
    for k, v in result.scores.items():
        print(f"  {k:<18}{v}")
    print(f"\n[단어] {len(result.words)}개")
    for w in result.words:
        print(f"  {w.start_ms:>7}ms ~ {w.end_ms:>7}ms  {w.w:<15} acc={w.accuracy}")

    out = src.with_suffix(".azure.json")
    out.write_text(json.dumps(result.raw, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n원본 응답 저장: {out}")


if __name__ == "__main__":
    main()

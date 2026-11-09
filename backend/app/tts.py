"""질문·표현 음성 만들기 (macOS `say`). 음성이 없는 것만 만들고 questions.csv의 audio_file을 채운다.
표현은 예문을 읽어 frontend/public/audio/expressions/{id}.m4a로 만든다.
사용: uv run python -m app.tts && uv run python -m app.seed
다시 만들고 싶은 문항은 audio_file 칸을 비우거나 파일을 지운 뒤 다시 실행한다."""

import csv
import subprocess
from pathlib import Path

from app.seed import SEED_DIR

VOICE = "Samantha"
RATE = 165  # 분당 단어 수. 기본(약 175)보다 조금 느리게
PUBLIC_AUDIO = SEED_DIR.parent.parent / "frontend" / "public" / "audio"
AUDIO_DIR = PUBLIC_AUDIO / "questions"


def say(text: str, out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "say",
        "-v",
        VOICE,
        "-r",
        str(RATE),
        "-o",
        str(out),
        "--file-format=m4af",
        "--data-format=aac",
    ]
    subprocess.run([*cmd, text], check=True)


def main() -> None:
    csv_path = SEED_DIR / "questions.csv"
    with csv_path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)

    made = 0
    for r in rows:
        name = f"{r['id']}.m4a"
        if r["audio_file"] == name and (AUDIO_DIR / name).exists():
            continue
        say(r["text"], AUDIO_DIR / name)
        r["audio_file"] = name
        made += 1
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    with (SEED_DIR / "expressions.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out = PUBLIC_AUDIO / "expressions" / f"{r['id']}.m4a"
            if not out.exists():
                say(r["example"].replace("…", ","), out)  # 말줄임표는 쉼표처럼 잠깐 쉬게
                made += 1
    print(f"음성 {made}개 만듦 → {PUBLIC_AUDIO}")


if __name__ == "__main__":
    main()

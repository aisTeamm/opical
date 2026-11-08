"""질문 음성 만들기 (macOS `say`). 음성이 없는 문항만 만들고 questions.csv의 audio_file을 채운다.
사용: uv run python -m app.tts && uv run python -m app.seed
다시 만들고 싶은 문항은 audio_file 칸을 비우거나 파일을 지운 뒤 다시 실행한다."""

import csv
import subprocess

from app.seed import SEED_DIR

VOICE = "Samantha"
RATE = 165  # 분당 단어 수. 기본(약 175)보다 조금 느리게
AUDIO_DIR = SEED_DIR.parent.parent / "frontend" / "public" / "audio" / "questions"


def main() -> None:
    csv_path = SEED_DIR / "questions.csv"
    with csv_path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)

    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    made = 0
    for r in rows:
        name = f"{r['id']}.m4a"
        out = AUDIO_DIR / name
        if r["audio_file"] == name and out.exists():
            continue
        subprocess.run(
            [
                "say",
                "-v",
                VOICE,
                "-r",
                str(RATE),
                "-o",
                str(out),
                "--file-format=m4af",
                "--data-format=aac",
                r["text"],
            ],
            check=True,
        )
        r["audio_file"] = name
        made += 1

    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"음성 {made}개 만듦 → {AUDIO_DIR}")


if __name__ == "__main__":
    main()

"""모델 스파이크: 계정에서 쓸 수 있는 목록 모델과 받아쓰기 모델별 결과를 비교한다.
사용 (ai_part/에서): uv run python -m scripts.model_spike <음성 파일>

- /v1/models ∩ core/models.yaml
- 받아쓰기 모델별: 소요 시간, 단어 수, 필러 수(um·uh), 단어 시각 수신 여부
- word_timestamps가 false인 모델에도 단어 시각을 요청해 지원 여부를 확인한다 (research R1)
"""

import sys
import tempfile
import time
from pathlib import Path

from core.config import get_settings
from core.model_catalog import load_catalog
from demo.models import available_ids
from worker.audio import ensure_wav_16k_mono
from worker.metrics.text import tokenize
from worker.stt.openai_stt import transcribe


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    s = get_settings()
    if not s.openai_api_key:
        raise SystemExit("OPENAI_API_KEY 가 설정되지 않았습니다 (.env 확인)")
    catalog = load_catalog()

    ids = available_ids(s)
    print("[계정에서 사용 가능 여부]")
    for kind in ("stt", "llm"):
        for m in getattr(catalog, kind):
            mark = "?" if ids is None else ("O" if m.id in ids else "X")
            print(f"  {mark} {kind:<3} {m.id}")

    fillers = set(s.filler_words)
    with tempfile.TemporaryDirectory() as tmp:
        wav = ensure_wav_16k_mono(Path(sys.argv[1]), Path(tmp))
        print("\n[받아쓰기 비교]")
        for m in catalog.stt:
            if ids is not None and m.id not in ids:
                continue
            for probe in (False, True) if not m.word_timestamps else (True,):
                opt = m.model_copy(update={"word_timestamps": probe})
                t0 = time.monotonic()
                try:
                    r = transcribe(wav, opt, s)
                except Exception as e:
                    print(f"  {m.id:<24} 단어시각요청={probe!s:<5} 실패: {type(e).__name__}: {e}")
                    continue
                tokens = tokenize(r.text)
                print(
                    f"  {m.id:<24} 단어시각요청={probe!s:<5} {time.monotonic() - t0:5.1f}s"
                    f"  단어 {len(tokens):>3}  필러 {sum(t in fillers for t in tokens):>2}"
                    f"  단어시각 {len(r.words):>3}"
                )
                print(f"      {r.text[:120]}")


if __name__ == "__main__":
    main()

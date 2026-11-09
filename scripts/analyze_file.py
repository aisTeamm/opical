"""음성 파일 하나를 화면 없이 전체 분석한다 (FR-019).
사용 (ai_part/에서):
  uv run python -m scripts.analyze_file <audio> --question q1
  uv run python -m scripts.analyze_file <audio> --question q3 \
      --save-sample sample_ih --label "강한 답변"
  uv run python -m scripts.analyze_file demo/samples/sample_ih.wav --question q3 \
      --from-raw demo/samples/sample_ih.json [--no-llm]

--stt-model / --llm-model: core/models.yaml의 모델 (없으면 Settings 기본값)
--from-raw: 저장된 stt_raw(또는 001 형식 azure_raw)로 받아쓰기 없이 다시 계산 (절대 규칙 6)
--no-llm:   --from-raw와 함께 쓰며, 이전 평가를 그대로 재사용 (LLM 호출 없음)
"""

import argparse
import json
import logging
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any

from ai_schemas import AnalyzeContext, OpicLevel
from core.model_catalog import load_catalog
from demo.samples_store import SAMPLES_DIR, questions, save_sample
from worker.analysis import analyze
from worker.audio import ensure_wav_16k_mono
from worker.llm.evaluate import LlmEvaluation
from worker.stt.raw import from_sample


def _reuse_llm(prev: dict[str, Any]):  # type: ignore[no-untyped-def]
    r = prev["payload"]["result"]
    ev = LlmEvaluation.model_validate(
        {
            "scores": r["evaluation"]["scores"],
            "summary": r["evaluation"]["summary"],
            "strengths": r["evaluation"]["strengths"],
            "weaknesses": r["evaluation"]["weaknesses"],
            "corrections": r["corrections"],
            "model_answer": r["model_answer"]["text"],
        }
    )
    return lambda *_, **__: ev


def main() -> None:
    catalog = load_catalog()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("audio", type=Path)
    p.add_argument("--question", required=True, choices=sorted(questions()))
    p.add_argument("--target-level", choices=[lv.value for lv in OpicLevel])
    p.add_argument("--stt-model", choices=[m.id for m in catalog.stt])
    p.add_argument("--llm-model", choices=[m.id for m in catalog.llm])
    p.add_argument("--from-raw", type=Path)
    p.add_argument("--no-llm", action="store_true")
    p.add_argument("--save-sample", metavar="ID")
    p.add_argument("--label", default="")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    prev = json.loads(a.from_raw.read_text(encoding="utf-8")) if a.from_raw else None
    kw: dict[str, Any] = {"stt_model": a.stt_model, "llm_model": a.llm_model}
    if prev:
        kw["stt_raw"] = from_sample(prev)
        if a.no_llm:
            kw["llm"] = _reuse_llm(prev)
    elif a.no_llm:
        sys.exit("--no-llm은 --from-raw와 함께 써야 합니다")

    target = OpicLevel(a.target_level) if a.target_level else None
    context = AnalyzeContext(self_level=3, target_level=target)
    question = questions()[a.question]
    out = analyze(a.audio, question, context, job_id=f"cli-{a.audio.stem}", **kw)

    print(json.dumps(out.payload.model_dump(mode="json"), ensure_ascii=False, indent=2))
    print(f"\n[모델] {out.models}  [소요 ms] {out.timings_ms}")
    print("\n[등급 근거]")
    for e in out.grade_evidence:
        mark = {True: "O", False: "X", None: "-"}[e["passed"]]
        print(f"  {mark} {e['metric']:<18} {e['actual']!s:>8}  ({e['op']} {e['threshold']})")

    if a.save_sample:
        if out.payload.status != "done":
            sys.exit("실패한 결과는 샘플로 저장하지 않습니다")
        with tempfile.TemporaryDirectory() as tmp:
            wav = ensure_wav_16k_mono(a.audio, Path(tmp))
            dst = SAMPLES_DIR / f"{a.save_sample}.wav"
            if wav.resolve() != dst.resolve():
                shutil.copyfile(wav, dst)
        path = save_sample(
            a.save_sample,
            {
                "id": a.save_sample,
                "label": a.label or a.save_sample,
                "question_id": a.question,
                "payload": out.payload.model_dump(mode="json"),
                "grade_evidence": out.grade_evidence,
                "stt_raw": out.stt_raw,
            },
        )
        print(f"\n샘플 저장: {path}")


if __name__ == "__main__":
    main()

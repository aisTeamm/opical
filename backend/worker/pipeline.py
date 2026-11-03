"""분석 파이프라인: convert → stt → vad → metrics → predict → llm.

- 단계마다 analysis_jobs.stage를 갱신한다.
- 멱등이어야 한다 (같은 메시지를 두 번 받아도 결과가 같음).
- 재분석(reuse_raw=True)이고 azure_raw가 있으면 stt 단계를 건너뛴다 (절대 규칙 6).
"""

import logging
from collections.abc import Callable
from enum import StrEnum

from worker.messages import AnalysisMessage

log = logging.getLogger(__name__)


class Stage(StrEnum):
    CONVERT = "convert"
    STT = "stt"
    VAD = "vad"
    METRICS = "metrics"
    PREDICT = "predict"
    LLM = "llm"


StageFn = Callable[[AnalysisMessage], None]


def _todo(stage: Stage) -> StageFn:
    def run(msg: AnalysisMessage) -> None:
        log.info("stage %s not implemented yet (answer_id=%s)", stage, msg.answer_id)

    return run


# 기능 PR에서 하나씩 실제 구현으로 교체한다
STAGES: list[tuple[Stage, StageFn]] = [(s, _todo(s)) for s in Stage]


def run(msg: AnalysisMessage) -> None:
    for stage, fn in STAGES:
        log.info("answer=%s stage=%s", msg.answer_id, stage)
        fn(msg)

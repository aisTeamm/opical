"""분석 Lambda 진입점 (SQS 트리거). 부분 실패는 batchItemFailures로 SQS에 돌려준다."""

import json
import logging
from typing import Any

from worker import pipeline
from worker.messages import AnalysisMessage

logging.getLogger().setLevel(logging.INFO)
log = logging.getLogger(__name__)


def handler(event: dict[str, Any], _context: object) -> dict[str, list[dict[str, str]]]:
    failures: list[dict[str, str]] = []
    for record in event.get("Records", []):
        try:
            msg = AnalysisMessage.model_validate(json.loads(record["body"]))
            pipeline.run(msg)
        except Exception:
            log.exception("analysis failed: messageId=%s", record.get("messageId"))
            failures.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failures}

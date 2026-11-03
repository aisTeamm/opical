"""로컬 분석 워커: LocalStack SQS를 폴링해서 handler를 호출한다.
사용: uv run python -m worker.local"""

import logging
import time

import boto3

from core.config import get_settings
from worker.handler import handler

logging.basicConfig(level=logging.INFO)


def main() -> None:
    s = get_settings()
    if not s.sqs_analysis_queue_url:
        raise SystemExit("SQS_ANALYSIS_QUEUE_URL 이 설정되지 않았습니다 (.env 확인)")
    sqs = boto3.client("sqs", region_name=s.aws_region, endpoint_url=s.aws_endpoint_url)
    logging.info("polling %s", s.sqs_analysis_queue_url)
    while True:
        resp = sqs.receive_message(
            QueueUrl=s.sqs_analysis_queue_url, MaxNumberOfMessages=5, WaitTimeSeconds=10
        )
        msgs = resp.get("Messages", [])
        if not msgs:
            continue
        event = {"Records": [{"messageId": m["MessageId"], "body": m["Body"]} for m in msgs]}
        failed = {f["itemIdentifier"] for f in handler(event, None)["batchItemFailures"]}
        for m in msgs:
            if m["MessageId"] not in failed:
                sqs.delete_message(
                    QueueUrl=s.sqs_analysis_queue_url, ReceiptHandle=m["ReceiptHandle"]
                )
        time.sleep(0.5)


if __name__ == "__main__":
    main()

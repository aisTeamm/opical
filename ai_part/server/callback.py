"""AI 서버 → 백엔드 콜백 (POST callback_url, 본문 CallbackPayload)."""

import logging
import time
from collections.abc import Callable

import httpx

from ai_schemas import CallbackPayload

log = logging.getLogger(__name__)

TOKEN_HEADER = "X-AI-Callback-Token"
RETRY_DELAYS = (1.0, 2.0, 4.0)  # 첫 시도 뒤 최대 3번 재시도


def send_callback(
    url: str,
    payload: CallbackPayload,
    token: str | None,
    *,
    client: httpx.Client | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    """2xx를 받으면 True. 로그에는 job·attempt·상태만 남긴다 (본문·토큰 금지)."""
    headers = {"Content-Type": "application/json"}
    if token:
        headers[TOKEN_HEADER] = token
    body = payload.model_dump_json()
    own = client is None
    http = client or httpx.Client(timeout=10)
    try:
        for i in range(len(RETRY_DELAYS) + 1):
            try:
                r = http.post(url, content=body, headers=headers)
                if r.is_success:
                    log.info("callback ok job=%s attempt=%s", payload.job_id, payload.attempt)
                    return True
                status: object = r.status_code
            except httpx.HTTPError as e:
                status = type(e).__name__
            log.warning(
                "callback failed job=%s attempt=%s try=%d status=%s",
                payload.job_id, payload.attempt, i + 1, status,
            )
            if i < len(RETRY_DELAYS):
                sleep(RETRY_DELAYS[i])
        log.error("callback gave up job=%s attempt=%s", payload.job_id, payload.attempt)
        return False
    finally:
        if own:
            http.close()

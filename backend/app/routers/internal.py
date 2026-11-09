"""AI 서버만 부르는 콜백."""

import hmac
from typing import Annotated, Any

from fastapi import APIRouter, Body, Header, Response
from pydantic import ValidationError

from app.deps import DB
from app.errors import AppError
from app.services.expressions import expression_of, expressions, used_in
from core.config import get_settings
from core.models import Attempt
from core.schemas.ai import CallbackPayload

router = APIRouter(prefix="/internal", include_in_schema=False)

# AI 서버(ai_part/server/callback.py)가 보내는 헤더 이름
CALLBACK_HEADER = "X-AI-Callback-Token"


@router.post("/ai/callback", status_code=204)
def ai_callback(
    body: Annotated[dict[str, Any], Body()],
    db: DB,
    token: Annotated[str, Header(alias=CALLBACK_HEADER)] = "",
) -> Response:
    # 1. 비밀 헤더 확인
    if not hmac.compare_digest(token, get_settings().callback_token):
        raise AppError(401, "UNAUTHORIZED", "invalid callback secret")
    try:
        payload = CallbackPayload.model_validate(body)
    except ValidationError as e:
        raise AppError(400, "VALIDATION_ERROR", "invalid callback payload") from e

    # 2. attempt 조회 → 3. 이미 끝났거나 그만둔 것이면 무시 (같은 콜백이 두 번 와도 한 번만 처리)
    a = db.get(Attempt, payload.job_id)
    if a is None or a.status in ("done", "canceled"):
        return Response(status_code=204)

    if payload.status == "done":
        # 계약 파일에 아직 없는 필드(팀원이 추가할 밑줄 위치 등)도 남기려고 원본 그대로 저장
        a.result = body["result"]
        a.status = "done"
        a.error_code = None
        expr = expression_of(expressions(db), a.local_date)
        if expr and payload.result and used_in(expr.text, payload.result.transcript.text):
            a.used_expression_id = expr.id
    else:
        a.status = "failed"
        a.error_code = payload.error.code.value if payload.error else "INTERNAL"
    db.commit()
    return Response(status_code=204)

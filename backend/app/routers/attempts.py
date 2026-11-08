"""연습 한 번: attempt 만들기 → S3 업로드 → 제출 → 상태 조회."""

from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter

from app.deps import DB, CurrentUser
from app.services.storage import presign_upload, recording_key
from core.models import Attempt
from core.schemas.attempt import CreateAttemptRequest, CreateAttemptResponse

router = APIRouter(prefix="/attempts", tags=["attempts"])


@router.post("", response_model=CreateAttemptResponse, status_code=201)
def create_attempt(body: CreateAttemptRequest, user: CurrentUser, db: DB) -> CreateAttemptResponse:
    attempt_id = f"att_{uuid4().hex}"
    key = recording_key(user.id, attempt_id)
    db.add(
        Attempt(
            id=attempt_id,
            user_id=user.id,
            mode=body.mode,
            question_id=body.question_id,
            s3_key=key,
            local_date=datetime.now(ZoneInfo(user.timezone)).date(),
        )
    )
    db.commit()
    return CreateAttemptResponse(attempt_id=attempt_id, upload_url=presign_upload(key))

"""연습 한 번: attempt 만들기 → S3 업로드 → 제출 → 상태 조회."""

from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, BackgroundTasks
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.deps import DB, CurrentUser
from app.errors import AppError
from app.routers.practice import DAILY_LIMIT, to_out, today_counts
from app.services.analysis import request_analysis
from app.services.storage import presign_download, presign_upload, recording_key
from core.models import Attempt, Egg, Question, User
from core.schemas.attempt import (
    AttemptOut,
    CreateAttemptRequest,
    CreateAttemptResponse,
    PreviousTry,
    SubmitRequest,
    SubmitResponse,
)

router = APIRouter(prefix="/attempts", tags=["attempts"])


def _own_attempt(db: DB, user: User, attempt_id: str) -> Attempt:
    a = db.get(Attempt, attempt_id)
    if a is None or a.user_id != user.id:
        raise AppError(404, "NOT_FOUND", "연습 기록을 찾을 수 없어요")
    return a


@router.post("", response_model=CreateAttemptResponse, status_code=201)
def create_attempt(body: CreateAttemptRequest, user: CurrentUser, db: DB) -> CreateAttemptResponse:
    if db.get(Question, body.question_id) is None:
        raise AppError(404, "NOT_FOUND", "문항을 찾을 수 없어요")
    local_date = datetime.now(ZoneInfo(user.timezone)).date()
    tried = today_counts(db, user.id, local_date).get(body.question_id, 0)
    if tried >= DAILY_LIMIT:
        raise AppError(409, "DAILY_LIMIT", "같은 문항은 하루 3번까지 할 수 있어요")
    attempt_id = f"att_{uuid4().hex}"
    key = recording_key(user.id, attempt_id)
    db.add(
        Attempt(
            id=attempt_id,
            user_id=user.id,
            mode=body.mode,
            question_id=body.question_id,
            attempt_no=tried + 1,
            s3_key=key,
            local_date=local_date,
        )
    )
    db.commit()
    return CreateAttemptResponse(attempt_id=attempt_id, upload_url=presign_upload(key))


@router.post("/{attempt_id}/submit", response_model=SubmitResponse)
def submit_attempt(
    attempt_id: str, body: SubmitRequest, user: CurrentUser, db: DB, background: BackgroundTasks
) -> SubmitResponse:
    """업로드가 끝났다는 신호. 알은 여기서 준다 (AI 결과를 기다리지 않음)."""
    a = _own_attempt(db, user, attempt_id)
    if a.status != "uploading":
        raise AppError(409, "ALREADY_SUBMITTED", "이미 제출한 녹음이에요")
    a.status = "analyzing"
    a.duration_sec = body.duration_sec
    # 이미 오늘 알이 있으면 아무것도 안 함. RETURNING으로 이번에 새로 놓였는지 안다
    placed = db.execute(
        insert(Egg)
        .values(user_id=user.id, local_date=a.local_date)
        .on_conflict_do_nothing()
        .returning(Egg.user_id)
    ).first()
    db.commit()
    background.add_task(request_analysis, a.id)
    return SubmitResponse(status="analyzing", egg_new=placed is not None)


@router.get("/{attempt_id}", response_model=AttemptOut)
def get_attempt(attempt_id: str, user: CurrentUser, db: DB) -> AttemptOut:
    """분석 대기 화면이 2초마다 부른다."""
    a = _own_attempt(db, user, attempt_id)
    return AttemptOut(
        id=a.id,
        mode=a.mode,
        status=a.status,
        attempt_no=a.attempt_no,
        previous=_previous_try(db, a),
        question=to_out(db.get(Question, a.question_id)),
        duration_sec=a.duration_sec,
        audio_url=presign_download(a.s3_key)
        if a.status != "uploading" and a.audio_deleted_at is None
        else None,
        audio_deleted=a.audio_deleted_at is not None,
        result=a.result if a.status == "done" else None,
        error_code=a.error_code,
        used_today_expression=a.used_expression_id is not None,
    )


def _previous_try(db: DB, a: Attempt) -> PreviousTry | None:
    """오늘 같은 문항의 바로 앞 시도(분석 완료된 것)"""
    prev = db.scalar(
        select(Attempt)
        .where(
            Attempt.user_id == a.user_id,
            Attempt.question_id == a.question_id,
            Attempt.local_date == a.local_date,
            Attempt.status == "done",
            Attempt.created_at < a.created_at,
        )
        .order_by(Attempt.created_at.desc())
        .limit(1)
    )
    if prev is None or prev.result is None:
        return None
    return PreviousTry(
        filler_count=prev.result["metrics"]["filler_count"],
        fix_count=len(prev.result.get("corrections", [])),
    )

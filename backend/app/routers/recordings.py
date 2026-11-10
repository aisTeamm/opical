"""내 녹음 관리: 목록·하나 지우기·전체 지우기.
녹음은 S3에만 있고(기기에 저장하지 않음), 지우면 S3 파일을 지우고 텍스트 결과는 남긴다."""

from datetime import UTC, datetime

from fastapi import APIRouter
from sqlalchemy import select

from app.deps import DB, CurrentUser
from app.errors import AppError
from app.services.storage import delete_recording, presign_download
from core.models import Attempt, Question
from core.schemas.recording import DeletedCount, RecordingItem

router = APIRouter(prefix="/me/recordings", tags=["recordings"])

SUBMITTED = ("analyzing", "done", "failed")


def _forget(a: Attempt) -> None:
    delete_recording(a.s3_key)  # S3에 없어도 오류 없이 지나간다
    a.audio_deleted_at = datetime.now(UTC)


@router.get("", response_model=list[RecordingItem])
def my_recordings(user: CurrentUser, db: DB) -> list[RecordingItem]:
    rows = db.execute(
        select(Attempt, Question)
        .join(Question, Question.id == Attempt.question_id)
        .where(
            Attempt.user_id == user.id,
            Attempt.status.in_(SUBMITTED),
            Attempt.audio_deleted_at.is_(None),
        )
        .order_by(Attempt.created_at.desc())
    ).all()
    return [
        RecordingItem(
            attempt_id=a.id,
            local_date=a.local_date,
            question_type=q.type,
            question_topic=q.topic,
            duration_sec=a.duration_sec,
            audio_url=presign_download(a.s3_key),
        )
        for a, q in rows
    ]


@router.delete("/{attempt_id}", response_model=DeletedCount)
def delete_one(attempt_id: str, user: CurrentUser, db: DB) -> DeletedCount:
    a = db.get(Attempt, attempt_id)
    if a is None or a.user_id != user.id:
        raise AppError(404, "NOT_FOUND", "녹음을 찾을 수 없어요")
    if a.audio_deleted_at is None:
        _forget(a)
        db.commit()
    return DeletedCount(deleted=1)


@router.delete("", response_model=DeletedCount)
def delete_all(user: CurrentUser, db: DB) -> DeletedCount:
    """제출하지 않고 업로드만 된 녹음까지 모두 지운다"""
    targets = db.scalars(
        select(Attempt).where(Attempt.user_id == user.id, Attempt.audio_deleted_at.is_(None))
    ).all()
    for a in targets:
        _forget(a)
    db.commit()
    return DeletedCount(deleted=len(targets))

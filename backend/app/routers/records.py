"""기록 탭. 지금은 연습(오늘의 연습·유형별·다시 해보기)만. 모의고사는 실제 진행이 생기면 붙인다."""

from fastapi import APIRouter
from sqlalchemy import select

from app.deps import DB, CurrentUser
from core.models import Attempt, Question
from core.schemas.record import RecordItem

router = APIRouter(prefix="/records", tags=["records"])

LIMIT = 100


def _note(result: dict) -> str:
    evaluation = result.get("evaluation") or {}
    weaknesses = evaluation.get("weaknesses") or []
    return weaknesses[0] if weaknesses else evaluation.get("summary", "")


@router.get("", response_model=list[RecordItem])
def records(user: CurrentUser, db: DB) -> list[RecordItem]:
    rows = db.execute(
        select(Attempt, Question)
        .join(Question, Question.id == Attempt.question_id)
        .where(Attempt.user_id == user.id, Attempt.status == "done")
        .order_by(Attempt.created_at.desc())
        .limit(LIMIT)
    ).all()
    return [
        RecordItem(
            attempt_id=a.id,
            mode=a.mode,
            local_date=a.local_date,
            created_at=a.created_at,
            question_type=q.type,
            question_topic=q.topic,
            attempt_no=a.attempt_no,
            note=_note(a.result or {}),
        )
        for a, q in rows
    ]

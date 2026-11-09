from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter

from app.deps import DB, CurrentUser
from app.errors import AppError
from app.services.exams import card_state, user_exams
from core.models import Exam
from core.schemas.exam import ExamIn, ExamOut, ExamPatch, ExamStatus

router = APIRouter(prefix="/me/exams", tags=["exams"])


def to_out(e: Exam) -> ExamOut:
    return ExamOut(
        id=e.id, exam_date=e.exam_date, target_level=e.target_level, result_level=e.result_level
    )


@router.get("", response_model=ExamStatus)
def exam_status(user: CurrentUser, db: DB) -> ExamStatus:
    exams = user_exams(db, user.id)
    state, exam = card_state(exams, datetime.now(ZoneInfo(user.timezone)).date())
    return ExamStatus(
        state=state, exam=to_out(exam) if exam else None, history=[to_out(e) for e in exams]
    )


@router.post("", response_model=ExamOut, status_code=201)
def register_exam(body: ExamIn, user: CurrentUser, db: DB) -> ExamOut:
    e = Exam(user_id=user.id, exam_date=body.exam_date, target_level=body.target_level)
    db.add(e)
    db.commit()
    return to_out(e)


@router.patch("/{exam_id}", response_model=ExamOut)
def update_exam(exam_id: int, body: ExamPatch, user: CurrentUser, db: DB) -> ExamOut:
    """날짜·목표 바꾸기, 또는 시험 뒤 받은 등급 입력"""
    e = db.get(Exam, exam_id)
    if e is None or e.user_id != user.id:
        raise AppError(404, "NOT_FOUND", "시험을 찾을 수 없어요")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(e, field, value)
    db.commit()
    return to_out(e)

"""문항 고르기."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import func, select

from app.deps import DB, CurrentUser
from app.errors import AppError
from core.models import Attempt, Profile, Question
from core.schemas.question import QuestionOut

router = APIRouter(prefix="/practice", tags=["practice"])


def to_out(q: Question) -> QuestionOut:
    # 질문 음성은 frontend/public/audio/questions/ 에 둔다 (Vite가 정적 파일로 서빙)
    audio_url = f"/audio/questions/{q.audio_file}" if q.audio_file else None
    return QuestionOut(id=q.id, type=q.type, topic=q.topic, text=q.text, audio_url=audio_url)


@router.get("/today", response_model=QuestionOut)
def today_question(user: CurrentUser, db: DB) -> QuestionOut:
    # ponytail: 고른 배경 설문 주제의 문항을 순서대로 돌린다. 최근 7일·난이도 규칙은 MVP 이후
    questions = db.scalars(
        select(Question)
        .where(Question.active)
        .order_by(Question.set_id, Question.set_order, Question.id)
    ).all()
    if not questions:
        raise AppError(404, "NOT_FOUND", "문항이 없어요. python -m app.seed를 먼저 실행해 주세요")
    profile = db.get(Profile, user.id)
    if profile:
        # 고른 주제에 문항이 하나도 없으면 전체에서 고른다
        questions = [q for q in questions if q.topic in profile.survey_topics] or questions
    done = db.scalar(
        select(func.count())
        .select_from(Attempt)
        .where(Attempt.user_id == user.id, Attempt.mode == "today", Attempt.status != "canceled")
    )
    # 유형별·다시 해보기로 오늘 3번 다 한 문항은 건너뛴다 (분석받기에서 막히지 않게)
    counts = today_counts(db, user.id, datetime.now(ZoneInfo(user.timezone)).date())
    start = (done or 0) % len(questions)
    for q in questions[start:] + questions[:start]:
        if counts.get(q.id, 0) < DAILY_LIMIT:
            return to_out(q)
    raise AppError(409, "DAILY_LIMIT", "오늘 연습할 수 있는 문항을 모두 했어요")


# 제출한 시도 (그만두거나 업로드만 하고 멈춘 것은 세지 않는다)
SUBMITTED = ("analyzing", "done", "failed")
DAILY_LIMIT = 3  # 같은 문항 하루 3번


def today_counts(db: DB, user_id: int, local_date: date) -> dict[str, int]:
    """오늘 문항별로 몇 번 제출했는지"""
    rows = db.execute(
        select(Attempt.question_id, func.count())
        .where(
            Attempt.user_id == user_id,
            Attempt.local_date == local_date,
            Attempt.status.in_(SUBMITTED),
        )
        .group_by(Attempt.question_id)
    ).all()
    return {qid: n for qid, n in rows}


@router.get("/type/{qtype}", response_model=QuestionOut)
def type_question(qtype: str, user: CurrentUser, db: DB) -> QuestionOut:
    """유형 안에서 1문항. 오늘 덜 한 문항부터, 같으면 지난번 다음 문항부터.
    오늘 3번 다 한 문항은 뺀다."""
    questions = db.scalars(
        select(Question).where(Question.active, Question.type == qtype).order_by(Question.id)
    ).all()
    if not questions:
        raise AppError(404, "NOT_FOUND", "이 유형의 문항이 아직 없어요")
    done = db.scalar(
        select(func.count())
        .select_from(Attempt)
        .join(Question, Question.id == Attempt.question_id)
        .where(Attempt.user_id == user.id, Attempt.mode == "type", Question.type == qtype)
        .where(Attempt.status.in_(SUBMITTED))
    )
    counts = today_counts(db, user.id, datetime.now(ZoneInfo(user.timezone)).date())
    start = (done or 0) % len(questions)
    ordered = questions[start:] + questions[:start]
    available = [q for q in ordered if counts.get(q.id, 0) < DAILY_LIMIT]
    if not available:
        raise AppError(409, "DAILY_LIMIT", "오늘은 이 유형을 충분히 연습했어요")
    # 오늘의 연습에서 방금 한 문항이 다시 나오지 않게, 오늘 덜 한 문항부터
    return to_out(min(available, key=lambda q: counts.get(q.id, 0)))


@router.get("/question/{question_id}", response_model=QuestionOut)
def one_question(question_id: str, user: CurrentUser, db: DB) -> QuestionOut:
    """다시 해보기에서 같은 문항을 다시 불러온다."""
    q = db.get(Question, question_id)
    if q is None:
        raise AppError(404, "NOT_FOUND", "문항을 찾을 수 없어요")
    return to_out(q)

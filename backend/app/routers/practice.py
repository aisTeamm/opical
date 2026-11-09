"""문항 고르기."""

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
    return to_out(questions[(done or 0) % len(questions)])

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import select

from app.deps import DB, CurrentUser
from app.errors import AppError
from app.services.expressions import expression_of, expressions
from core.models import Attempt, Expression
from core.schemas.expression import ExpressionDay, ExpressionOut

router = APIRouter(prefix="/expressions", tags=["expressions"])

RECENT_DAYS = 14  # 표현 모음에 보여 줄 기간


def to_out(e: Expression) -> ExpressionOut:
    return ExpressionOut(
        id=e.id,
        type=e.type,
        text=e.text,
        meaning=e.meaning,
        example=e.example,
        audio_url=f"/audio/expressions/{e.id}.m4a",
    )


def _today(tz: str) -> date:
    return datetime.now(ZoneInfo(tz)).date()


@router.get("/today", response_model=ExpressionOut)
def today_expression(user: CurrentUser, db: DB) -> ExpressionOut:
    e = expression_of(expressions(db), _today(user.timezone))
    if e is None:
        raise AppError(404, "NOT_FOUND", "표현이 없어요. python -m app.seed를 먼저 실행해 주세요")
    return to_out(e)


@router.get("", response_model=list[ExpressionDay])
def recent_expressions(user: CurrentUser, db: DB) -> list[ExpressionDay]:
    """최근 14일 동안의 오늘의 표현 (최근 날짜부터)"""
    all_expr = expressions(db)
    used = set(
        db.scalars(
            select(Attempt.used_expression_id).where(
                Attempt.user_id == user.id, Attempt.used_expression_id.is_not(None)
            )
        )
    )
    today = _today(user.timezone)
    out: list[ExpressionDay] = []
    seen: set[str] = set()
    for i in range(RECENT_DAYS):
        d = today - timedelta(days=i)
        e = expression_of(all_expr, d)
        if e is None or e.id in seen:
            continue
        seen.add(e.id)
        out.append(ExpressionDay(**to_out(e).model_dump(), date=d, used=e.id in used))
    return out

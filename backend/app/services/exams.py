"""시험 카드 상태 정하기. MY 화면과 온보딩(시험일)이 같은 규칙을 쓴다."""

from datetime import date
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.models import Exam

ExamState = Literal["needs_result", "upcoming", "has_result", "none"]


def user_exams(db: Session, user_id: int) -> list[Exam]:
    """최근 시험부터"""
    return list(
        db.scalars(
            select(Exam)
            .where(Exam.user_id == user_id)
            .order_by(Exam.exam_date.desc(), Exam.id.desc())
        )
    )


def upcoming(exams: list[Exam], today: date) -> Exam | None:
    """오늘 이후 가장 가까운 시험"""
    ahead = [e for e in exams if e.exam_date >= today and e.result_level is None]
    return min(ahead, key=lambda e: e.exam_date) if ahead else None


def card_state(exams: list[Exam], today: date) -> tuple[ExamState, Exam | None]:
    """1) 지난 시험에 결과가 없으면 결과 입력 2) 다가오는 시험 3) 가장 최근 결과 4) 없음"""
    past = [e for e in exams if e.exam_date < today]
    pending = next((e for e in past if e.result_level is None), None)
    if pending:
        return "needs_result", pending
    if nxt := upcoming(exams, today):
        return "upcoming", nxt
    done = next((e for e in exams if e.result_level), None)
    if done:
        return "has_result", done
    return "none", None

"""오늘의 표현 고르기와 "써 봤어요" 판단 (AI 계약에 없어서 백엔드가 한다)."""

import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.models import Expression


def expressions(db: Session) -> list[Expression]:
    return list(db.scalars(select(Expression).order_by(Expression.id)))


def expression_of(all_expressions: list[Expression], d: date) -> Expression | None:
    """날짜마다 하나. 모든 사용자에게 같은 날 같은 표현이 나온다."""
    if not all_expressions:
        return None
    return all_expressions[d.toordinal() % len(all_expressions)]


def _words(s: str) -> str:
    # 대소문자·문장부호·말줄임표는 무시하고 단어만 남긴다
    # ("Well, let me see…" → " well let me see ")
    return " " + " ".join(re.findall(r"[a-z']+", s.lower().replace("’", "'"))) + " "


def used_in(expression_text: str, transcript: str) -> bool:
    phrase = _words(expression_text)
    return phrase.strip() != "" and phrase in _words(transcript)

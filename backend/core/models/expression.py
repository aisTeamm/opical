from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Expression(TimestampMixin, Base):
    """오늘의 표현. seed/expressions.csv → python -m app.seed (AI 연동 명세 8장 양식)."""

    __tablename__ = "expressions"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)  # expr_001, 바꾸지 않음
    type: Mapped[str] = mapped_column(String(10))  # 어느 유형에 쓰는 표현인지, 또는 공통
    text: Mapped[str]  # 답변에 이 문구가 있으면 "써 봤어요"
    meaning: Mapped[str]
    example: Mapped[str]

from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Exam(TimestampMixin, Base):
    """실제 OPIc 시험. 온보딩의 시험일도 여기 저장한다 (MY 시험 카드 4가지 상태의 근거)."""

    __tablename__ = "exams"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    exam_date: Mapped[date] = mapped_column(Date)
    target_level: Mapped[str] = mapped_column(String(4))
    result_level: Mapped[str | None] = mapped_column(String(4))  # 시험 뒤 입력한 실제 등급

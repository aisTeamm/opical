from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Profile(TimestampMixin, Base):
    """온보딩에서 받는 값. 이 행이 있으면 온보딩을 마친 사용자다. 시험일은 exams에 저장한다."""

    __tablename__ = "profiles"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    target_level: Mapped[str] = mapped_column(String(4))  # IM1 ~ AL
    survey_topics: Mapped[list[str]] = mapped_column(ARRAY(String(20)))  # 배경 설문 주제
    self_level: Mapped[int]  # 자가 평가 1~6

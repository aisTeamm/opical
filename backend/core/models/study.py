from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Study(TimestampMixin, Base):
    __tablename__ = "studies"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str] = mapped_column(String(30))
    target_level: Mapped[str] = mapped_column(String(4))
    exam_date: Mapped[date | None] = mapped_column(Date)  # 없으면 "상시"
    capacity: Mapped[int]
    weekly_goal: Mapped[int]  # 주 며칠 알을 놓을지


class StudyMember(TimestampMixin, Base):
    """이번 주 알은 저장하지 않고 eggs로 계산한다 (알이 놓이면 자동 인증)."""

    __tablename__ = "study_members"

    study_id: Mapped[int] = mapped_column(
        ForeignKey("studies.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)


class StudyCheer(TimestampMixin, Base):
    """응원 👏: 오늘 알을 놓은 멤버에게 하루 한 번. 글 없이 누가 응원했는지만 남긴다."""

    __tablename__ = "study_cheers"

    study_id: Mapped[int] = mapped_column(
        ForeignKey("studies.id", ondelete="CASCADE"), primary_key=True
    )
    from_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    to_user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)

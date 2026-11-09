from datetime import date

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Egg(TimestampMixin, Base):
    """알이 놓인 날. 하루 한 줄 (user_id, local_date가 기본 키라 두 번 들어가지 않는다)."""

    __tablename__ = "eggs"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    local_date: Mapped[date] = mapped_column(Date, primary_key=True)
    stamp_level: Mapped[str | None] = mapped_column(String(4))  # 모의고사 본 날의 예상 수준
    shown: Mapped[bool] = mapped_column(default=False)  # 홈에서 알 놓기 연출을 보여 줬는지

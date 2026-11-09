from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class User(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("provider", "provider_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    provider: Mapped[str] = mapped_column(String(20))  # "kakao"
    provider_id: Mapped[str] = mapped_column(String(64))  # 카카오 회원번호
    name: Mapped[str] = mapped_column(String(50))
    # "밤 12시" 기준. 1차 시연은 Asia/Seoul 고정
    timezone: Mapped[str] = mapped_column(String(50), server_default="Asia/Seoul")

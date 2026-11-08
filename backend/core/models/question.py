from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Question(TimestampMixin, Base):
    """팀이 쓴 문항 은행. seed/questions.csv → python -m app.seed (AI 연동 명세 8장 양식)."""

    __tablename__ = "questions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # 한 번 정하면 바꾸지 않음
    type: Mapped[str] = mapped_column(String(10))  # 자기소개·묘사·루틴·경험·롤플레이·돌발·비교
    topic: Mapped[str] = mapped_column(String(20))  # 배경 설문 항목 이름과 같게
    difficulty: Mapped[int]  # 1~3
    text: Mapped[str]
    set_id: Mapped[str | None] = mapped_column(String(40))  # 콤보·롤플레이 묶음
    set_order: Mapped[int | None]
    audio_file: Mapped[str | None] = mapped_column(String(100))  # frontend/public/audio/questions/
    active: Mapped[bool] = mapped_column(default=True)

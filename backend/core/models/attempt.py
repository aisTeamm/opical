from datetime import date, datetime
from typing import Any

from sqlalchemy import Date, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from core.models.base import Base, TimestampMixin


class Attempt(TimestampMixin, Base):
    """문항 한 번 푼 기록. id는 AI 요청의 job_id로 쓴다."""

    __tablename__ = "attempts"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    mode: Mapped[str] = mapped_column(String(10))  # today | type | retry
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"))
    attempt_no: Mapped[int] = mapped_column(default=1)  # 같은 문항 몇 번째 시도인지 (AI attempt)
    s3_key: Mapped[str] = mapped_column(String(200))
    duration_sec: Mapped[float | None]
    # uploading → analyzing → done / failed / canceled
    status: Mapped[str] = mapped_column(String(12), default="uploading")
    result: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # AI 결과 JSON 그대로
    error_code: Mapped[str | None] = mapped_column(String(30))  # failed일 때 AI ErrorCode 등
    # 사용자가 녹음을 지운 때. S3 파일은 지우고 텍스트 결과(받아쓰기·피드백)는 남긴다
    audio_deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # 그날의 오늘의 표현을 답변에서 썼으면 그 표현 (결과가 올 때 정한다)
    used_expression_id: Mapped[str | None] = mapped_column(ForeignKey("expressions.id"))
    # 사용자 timezone 기준 날짜. 만들 때 정한다 (밤 11시 59분에 시작하면 그날의 알)
    local_date: Mapped[date] = mapped_column(Date)

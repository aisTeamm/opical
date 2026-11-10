from datetime import date

from pydantic import BaseModel


class RecordingItem(BaseModel):
    attempt_id: str
    local_date: date
    question_type: str
    question_topic: str
    duration_sec: float | None
    audio_url: str  # 1시간짜리 임시 주소 (presigned GET)


class DeletedCount(BaseModel):
    deleted: int

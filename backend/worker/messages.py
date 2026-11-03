"""SQS 메시지 형식 (docs/API.md §10)."""

from datetime import datetime

from pydantic import BaseModel


class AnalysisMessage(BaseModel):
    job_id: str
    answer_id: str
    s3_bucket: str
    s3_key: str
    mime_type: str
    question_text: str
    target_grade: str | None = None
    reuse_raw: bool = False
    enqueued_at: datetime

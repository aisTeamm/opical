from typing import Literal

from pydantic import BaseModel


class CreateAttemptRequest(BaseModel):
    mode: Literal["today", "type", "retry"]
    question_id: str


class CreateAttemptResponse(BaseModel):
    attempt_id: str
    upload_url: str  # 이 주소로 녹음을 PUT (Content-Type: audio/wav)
    content_type: Literal["audio/wav"] = "audio/wav"

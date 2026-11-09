from typing import Literal

from pydantic import BaseModel, Field

from core.schemas.ai import AnalyzeResult
from core.schemas.question import QuestionOut

AttemptStatus = Literal["uploading", "analyzing", "done", "failed", "canceled"]


class CreateAttemptRequest(BaseModel):
    mode: Literal["today", "type", "retry"]
    question_id: str


class CreateAttemptResponse(BaseModel):
    attempt_id: str
    upload_url: str  # 이 주소로 녹음을 PUT (Content-Type: audio/wav)
    content_type: Literal["audio/wav"] = "audio/wav"


class SubmitRequest(BaseModel):
    duration_sec: float = Field(ge=0, le=200)


class SubmitResponse(BaseModel):
    status: AttemptStatus
    egg_new: bool  # 이 제출로 오늘 알이 처음 놓였으면 true


class AttemptOut(BaseModel):
    id: str
    mode: str
    status: AttemptStatus
    question: QuestionOut
    duration_sec: float | None
    audio_url: str | None  # 내 녹음 다시 듣기 (presigned GET)
    result: AnalyzeResult | None  # AI 결과 그대로 (status가 done일 때)
    error_code: str | None

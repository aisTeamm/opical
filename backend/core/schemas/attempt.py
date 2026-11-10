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


class PreviousTry(BaseModel):
    """같은 문항을 오늘 직전에 시도한 결과 요약 (다시 해보기 비교 한 줄용)"""

    filler_count: int
    fix_count: int


class AttemptOut(BaseModel):
    id: str
    mode: str
    status: AttemptStatus
    attempt_no: int  # 오늘 이 문항 몇 번째 시도인지 (3이면 더 다시 할 수 없음)
    previous: PreviousTry | None
    question: QuestionOut
    duration_sec: float | None
    audio_url: str | None  # 내 녹음 다시 듣기 (presigned GET). 지웠으면 없음
    audio_deleted: bool  # 사용자가 녹음을 지웠는지
    result: AnalyzeResult | None  # AI 결과 그대로 (status가 done일 때)
    error_code: str | None
    used_today_expression: bool  # 그날의 오늘의 표현을 답변에서 썼는지

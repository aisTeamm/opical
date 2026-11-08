"""
백엔드 <-> AI 서버 데이터 계약 (schema_version = 1)
백엔드와 AI 서버가 같은 파일을 복사해 쓰거나 공용 패키지로 공유한다.
"""
from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, HttpUrl, model_validator

SCHEMA_VERSION = 1


# ---------- 공통 Enum ----------

class AudioFormat(str, Enum):
    webm = "webm"
    mp4 = "mp4"
    m4a = "m4a"
    wav = "wav"


class QuestionType(str, Enum):
    self_intro = "self_intro"            # 자기소개
    description = "description"          # 묘사
    routine = "routine"                  # 루틴/습관
    past_experience = "past_experience"  # 과거 경험
    comparison = "comparison"            # 비교/변화
    roleplay_ask = "roleplay_ask"        # 롤플레이: 질문하기
    roleplay_solve = "roleplay_solve"    # 롤플레이: 문제 해결


class OpicLevel(str, Enum):
    NL = "NL"
    NM = "NM"
    NH = "NH"
    IL = "IL"
    IM1 = "IM1"
    IM2 = "IM2"
    IM3 = "IM3"
    IH = "IH"
    AL = "AL"


class ErrorCode(str, Enum):
    AUDIO_NOT_FOUND = "AUDIO_NOT_FOUND"        # S3에 파일 없음
    UNSUPPORTED_FORMAT = "UNSUPPORTED_FORMAT"  # 디코딩 불가
    AUDIO_TOO_SHORT = "AUDIO_TOO_SHORT"        # 너무 짧은 답변
    NO_SPEECH = "NO_SPEECH"                    # 음성이 인식되지 않음
    STT_FAILED = "STT_FAILED"
    LLM_FAILED = "LLM_FAILED"                  # LLM 오류 / JSON 파싱 실패
    TIMEOUT = "TIMEOUT"
    INTERNAL = "INTERNAL"


# ---------- 요청: 백엔드 -> AI 서버 (POST /ai/analyze) ----------

class AudioRef(BaseModel):
    bucket: str
    key: str
    format: AudioFormat
    duration_sec: Optional[float] = Field(None, ge=0)


class Question(BaseModel):
    id: str
    text: str
    type: QuestionType


class Survey(BaseModel):
    job: Optional[str] = None
    residence: Optional[str] = None
    hobbies: list[str] = []


class AnalyzeContext(BaseModel):
    self_level: int = Field(..., ge=1, le=6)
    target_level: Optional[OpicLevel] = None
    survey: Optional[Survey] = None


class AnalyzeRequest(BaseModel):
    schema_version: Literal[1] = SCHEMA_VERSION
    job_id: str
    attempt: int = Field(1, ge=1)
    audio: AudioRef
    question: Question
    context: AnalyzeContext
    callback_url: HttpUrl
    requested_at: datetime


class AnalyzeAccepted(BaseModel):
    """/ai/analyze 즉시 응답 (202)"""
    job_id: str
    accepted: bool = True


# ---------- 콜백: AI 서버 -> 백엔드 (POST /internal/ai/callback) ----------

class Word(BaseModel):
    word: str
    start: float                       # 초
    end: float
    accuracy: Optional[float] = Field(None, ge=0, le=100)


class Transcript(BaseModel):
    text: str
    words: list[Word] = []


class Metrics(BaseModel):
    duration_sec: float
    word_count: int
    wpm: float
    pause_ratio: float = Field(..., ge=0, le=1)
    long_pause_count: int              # 2초 이상 침묵 횟수
    filler_count: int                  # um, uh, like 등


class Pronunciation(BaseModel):
    accuracy: float = Field(..., ge=0, le=100)
    fluency: float = Field(..., ge=0, le=100)
    prosody: Optional[float] = Field(None, ge=0, le=100)


class Scores(BaseModel):
    fluency: int = Field(..., ge=1, le=5)
    grammar: int = Field(..., ge=1, le=5)
    vocabulary: int = Field(..., ge=1, le=5)
    task_completion: int = Field(..., ge=1, le=5)


class Evaluation(BaseModel):
    estimated_level: OpicLevel
    scores: Scores
    summary: str                       # 한국어 총평 2~3문장
    strengths: list[str] = []
    weaknesses: list[str] = []


class Correction(BaseModel):
    original: str
    corrected: str
    category: Literal["grammar", "vocabulary", "expression"]
    explanation: str                   # 한국어


class ModelAnswer(BaseModel):
    text: str
    level: OpicLevel


class AnalyzeResult(BaseModel):
    transcript: Transcript
    metrics: Metrics
    pronunciation: Optional[Pronunciation] = None
    evaluation: Evaluation
    corrections: list[Correction] = []
    model_answer: ModelAnswer


class AnalyzeError(BaseModel):
    code: ErrorCode
    message: str
    retryable: bool


class ProcessingMeta(BaseModel):
    started_at: datetime
    finished_at: datetime
    stt_provider: Optional[str] = None
    llm_model: Optional[str] = None


class CallbackPayload(BaseModel):
    schema_version: Literal[1] = SCHEMA_VERSION
    job_id: str
    attempt: int
    status: Literal["done", "failed"]
    result: Optional[AnalyzeResult] = None
    error: Optional[AnalyzeError] = None
    meta: ProcessingMeta

    @model_validator(mode="after")
    def check_result_or_error(self):
        if self.status == "done" and (self.result is None or self.error is not None):
            raise ValueError("status=done 이면 result만 있어야 합니다")
        if self.status == "failed" and (self.error is None or self.result is not None):
            raise ValueError("status=failed 이면 error만 있어야 합니다")
        return self

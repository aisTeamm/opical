from datetime import date
from typing import Literal

from pydantic import BaseModel

from core.schemas.profile import TargetLevel

ResultLevel = Literal["NL", "NM", "NH", "IL", "IM1", "IM2", "IM3", "IH", "AL"]


class ExamIn(BaseModel):
    exam_date: date
    target_level: TargetLevel


class ExamPatch(BaseModel):
    exam_date: date | None = None
    target_level: TargetLevel | None = None
    result_level: ResultLevel | None = None


class ExamOut(BaseModel):
    id: int
    exam_date: date
    target_level: str
    result_level: str | None


class ExamStatus(BaseModel):
    # needs_result: 시험이 끝났어요 · 결과 입력하기 / upcoming: 다음 시험 D-day
    # has_result: ○○ 받음 · 다음 시험 등록 / none: 시험 날짜 등록하기
    state: Literal["needs_result", "upcoming", "has_result", "none"]
    exam: ExamOut | None  # 카드에 보여 줄 시험
    history: list[ExamOut]  # 최근 시험부터

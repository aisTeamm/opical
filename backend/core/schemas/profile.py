from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

# 배경 설문 주제. 문항 CSV의 topic과 글자까지 같아야 한다 (AI 연동 명세 8장)
SurveyTopic = Literal[
    "학생", "혼자 거주", "카페", "영화", "음악", "조깅",
    "헬스", "국내 여행", "해외 여행", "요리", "공원", "쇼핑",
]  # fmt: skip
TargetLevel = Literal["IM1", "IM2", "IM3", "IH", "AL"]


class ProfileIn(BaseModel):
    target_level: TargetLevel
    exam_date: date | None  # 다가오는 시험일 (exams 테이블에 저장)
    survey_topics: list[SurveyTopic] = Field(min_length=3)
    self_level: int = Field(ge=1, le=6)


class ProfileOut(ProfileIn):
    pass

from datetime import date

from pydantic import BaseModel, Field

from core.schemas.profile import TargetLevel


class StudyIn(BaseModel):
    name: str = Field(min_length=2, max_length=30)
    target_level: TargetLevel
    exam_date: date | None
    capacity: int = Field(ge=2, le=10)
    weekly_goal: int = Field(ge=1, le=7)


class MemberWeek(BaseModel):
    user_id: int
    name: str
    eggs_this_week: int  # 이번 주(월요일부터) 알 개수
    today: bool  # 오늘 알을 놓았는지 (자동 인증)
    is_me: bool
    cheered_by: list[str]  # 오늘 이 멤버를 응원한 사람 이름 (오늘 인증한 멤버만)
    cheered_by_me: bool


class StudyOut(BaseModel):
    id: int
    name: str
    target_level: str
    exam_date: date | None
    capacity: int
    weekly_goal: int
    member_count: int
    is_member: bool
    members: list[MemberWeek]  # 멤버일 때만 채운다 (모집 중 목록에서는 빈 목록)


class StudyList(BaseModel):
    mine: list[StudyOut]
    open: list[StudyOut]  # 자리가 남은, 내가 아직 안 들어간 스터디


class CheerIn(BaseModel):
    to_user_id: int

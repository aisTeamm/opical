"""docs/API.md §1 인증 · 회원."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from core.enums import Grade


class SignupConsents(BaseModel):
    terms: bool
    privacy: bool
    azure_transfer: bool
    openai_transfer: bool
    research: bool = False


class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    nickname: str = Field(min_length=2, max_length=12)
    consents: SignupConsents
    consent_version: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserSummary(BaseModel):
    id: str
    email: EmailStr
    nickname: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int


class AuthResponse(TokenResponse):
    user: UserSummary


class UserMe(BaseModel):
    id: str
    email: EmailStr
    nickname: str
    target_grade: Grade | None
    exam_date: date | None
    onboarding_completed: bool
    survey_completed: bool


class UserUpdateRequest(BaseModel):
    nickname: str | None = Field(default=None, min_length=2, max_length=12)
    target_grade: Grade | None = None
    exam_date: date | None = None

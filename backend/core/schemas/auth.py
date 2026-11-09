from typing import Literal

from pydantic import BaseModel


class KakaoLoginRequest(BaseModel):
    code: str  # 카카오가 Redirect URI로 돌려준 인가 코드


class UserMe(BaseModel):
    id: int
    name: str
    onboarded: bool  # 온보딩(목표 등급·시험일·배경 설문·자가 평가)을 마쳤는지


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int
    user: UserMe
    is_new: bool  # 처음 가입했으면 true

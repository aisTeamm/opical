from typing import Literal

from pydantic import BaseModel


class KakaoLoginRequest(BaseModel):
    code: str  # 카카오가 Redirect URI로 돌려준 인가 코드


class UserMe(BaseModel):
    id: int
    name: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in: int
    user: UserMe
    is_new: bool  # 처음 가입했으면 true (온보딩은 1차 시연에서 뺐으므로 지금은 홈으로 감)

"""카카오 로그인.

흐름: 프론트 "카카오로 시작하기" → GET /auth/kakao/start (카카오로 이동)
→ 카카오가 Redirect URI(프론트 /auth/kakao?code=...)로 돌려보냄 → POST /auth/kakao
"""

from fastapi import APIRouter
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from app.deps import DB
from app.routers.users import to_user_me
from app.services.auth import fetch_kakao_user, issue_token, kakao_authorize_url
from core.config import get_settings
from core.models import User
from core.schemas.auth import AuthResponse, KakaoLoginRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/kakao/start", include_in_schema=False)
def kakao_start() -> RedirectResponse:
    # REST API 키를 프론트에 두지 않으려고 백엔드에서 카카오 주소를 만든다
    return RedirectResponse(kakao_authorize_url())


@router.post("/kakao", response_model=AuthResponse)
def kakao_login(body: KakaoLoginRequest, db: DB) -> AuthResponse:
    provider_id, nickname = fetch_kakao_user(body.code)
    user = db.scalar(select(User).where(User.provider == "kakao", User.provider_id == provider_id))
    is_new = user is None
    if user is None:
        user = User(provider="kakao", provider_id=provider_id, name=nickname)
        db.add(user)
        db.commit()
    # 기존 사용자는 이름을 덮어쓰지 않는다 (시연 초기화 스크립트가 '픽알'로 바꿔 둠)
    return AuthResponse(
        access_token=issue_token(user.id),
        expires_in=get_settings().jwt_ttl_sec,
        user=to_user_me(db, user),
        is_new=is_new,
    )

"""카카오 로그인과 우리 서비스 JWT."""

from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode

import httpx
import jwt

from app.errors import AppError
from core.config import get_settings

KAKAO_AUTHORIZE_URL = "https://kauth.kakao.com/oauth/authorize"
KAKAO_TOKEN_URL = "https://kauth.kakao.com/oauth/token"
KAKAO_ME_URL = "https://kapi.kakao.com/v2/user/me"


def kakao_authorize_url() -> str:
    s = get_settings()
    query = {
        "client_id": s.kakao_rest_api_key,
        "redirect_uri": s.kakao_redirect_uri,
        "response_type": "code",
    }
    return f"{KAKAO_AUTHORIZE_URL}?{urlencode(query)}"


def fetch_kakao_user(code: str) -> tuple[str, str]:
    """인가 코드 → (카카오 회원번호, 닉네임). 카카오 토큰은 여기서만 쓰고 저장하지 않는다."""
    s = get_settings()
    try:
        with httpx.Client(timeout=10) as client:
            res = client.post(
                KAKAO_TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "client_id": s.kakao_rest_api_key,
                    "client_secret": s.kakao_client_secret,
                    "redirect_uri": s.kakao_redirect_uri,
                    "code": code,
                },
            )
            res.raise_for_status()
            token = res.json()["access_token"]
            me = client.get(KAKAO_ME_URL, headers={"Authorization": f"Bearer {token}"})
            me.raise_for_status()
            body = me.json()
    except httpx.HTTPError as e:
        raise AppError(400, "KAKAO_AUTH_FAILED", "카카오 로그인에 실패했어요") from e

    nickname = (
        body.get("kakao_account", {}).get("profile", {}).get("nickname")
        or body.get("properties", {}).get("nickname")
        or "사용자"
    )
    return str(body["id"]), nickname


def issue_token(user_id: int) -> str:
    s = get_settings()
    exp = datetime.now(UTC) + timedelta(seconds=s.jwt_ttl_sec)
    return jwt.encode({"sub": str(user_id), "exp": exp}, s.jwt_secret, algorithm="HS256")


def read_token(token: str) -> int:
    try:
        payload = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"])
        return int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as e:
        raise AppError(401, "UNAUTHORIZED", "다시 로그인해 주세요") from e

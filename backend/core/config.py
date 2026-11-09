from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경 변수 (docs/CONTRIBUTING.md §7). 비밀 값은 서버에만 둔다."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "local"  # local | prod

    # Neon PostgreSQL 연결 주소 (sslmode=require 포함)
    database_url: str = "postgresql+psycopg://opical:opical@localhost:5432/opical"

    # 인증: 카카오 로그인 후 우리 JWT만 쓴다 (refresh 없음, 만료되면 다시 로그인)
    jwt_secret: str = "change-me-in-.env"
    jwt_ttl_sec: int = 7 * 24 * 3600
    kakao_rest_api_key: str = ""
    kakao_client_secret: str = ""
    kakao_redirect_uri: str = "http://localhost:5173/auth/kakao"

    # AWS S3 (녹음 저장, AI 서버가 같은 버킷에서 읽음)
    aws_region: str = "ap-northeast-2"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    s3_audio_bucket: str = "opical-audio"
    upload_url_ttl_sec: int = 300
    playback_url_ttl_sec: int = 3600

    # AI 서버. 개발 중에는 가짜 AI(mock_ai.py, :8100), 진짜 AI는 ai_part 서버(:8200)
    ai_base_url: str = "http://localhost:8100"
    ai_api_key: str = ""  # 백엔드 → AI 호출 인증 (X-API-Key)
    # AI가 결과를 돌려보낼 우리 주소. AI 서버도 노트북에서 띄우므로 localhost 그대로
    callback_base_url: str = "http://localhost:8000"
    # AI → 백엔드 콜백 인증. AI 서버(ai_part/.env)의 CALLBACK_TOKEN과 같은 값
    callback_token: str = "local-dev-secret"


@lru_cache
def get_settings() -> Settings:
    return Settings()

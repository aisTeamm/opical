from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경 변수 (docs/CONTRIBUTING.md §7). 비밀 값은 서버에만 둔다."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "local"  # local | prod

    # Neon PostgreSQL 연결 주소 (sslmode=require 포함)
    database_url: str = "postgresql+psycopg://opical:opical@localhost:5432/opical"

    # 인증 (PRD D4, API.md §1-1)
    jwt_secret: str = "change-me-in-.env"
    jwt_access_ttl_sec: int = 1800
    refresh_ttl_sec: int = 14 * 24 * 3600
    refresh_cookie_name: str = "opical_rt"
    cookie_secure: bool = False
    login_max_failures: int = 5
    login_lock_sec: int = 15 * 60

    # AWS S3 (녹음 저장, AI 서버가 같은 버킷에서 읽음)
    aws_region: str = "ap-northeast-2"
    s3_audio_bucket: str = "opical-audio"
    upload_url_ttl_sec: int = 300
    playback_url_ttl_sec: int = 3600


@lru_cache
def get_settings() -> Settings:
    return Settings()

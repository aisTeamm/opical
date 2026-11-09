from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """환경 변수 (docs/CONTRIBUTING.md §7). 비밀 값은 서버에만 둔다."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    env: str = "local"  # local | dev | prod

    # DB (PRD D5): 로컬 psycopg / 배포 RDS Data API
    database_url: str = "postgresql+psycopg://opical:opical@localhost:5432/opical"
    aurora_cluster_arn: str | None = None
    aurora_secret_arn: str | None = None

    # 인증 (PRD D4, API.md §1-1)
    jwt_secret: str = "change-me-in-.env"
    jwt_access_ttl_sec: int = 1800
    refresh_ttl_sec: int = 14 * 24 * 3600
    refresh_cookie_name: str = "opical_rt"
    cookie_secure: bool = False
    allowed_origins: list[str] = ["http://localhost:5173"]
    login_max_failures: int = 5
    login_lock_sec: int = 15 * 60

    # AWS
    aws_region: str = "ap-northeast-2"
    aws_endpoint_url: str | None = None  # 로컬 LocalStack
    s3_audio_bucket: str = "opical-audio-local"
    sqs_analysis_queue_url: str | None = None
    upload_url_ttl_sec: int = 300
    playback_url_ttl_sec: int = 3600

    # 녹음 정책 (PRD D8)
    max_recording_ms: int = 180_000
    max_upload_bytes: int = 20 * 1024 * 1024

    # 외부 API (worker 전용)
    openai_api_key: str | None = None
    azure_speech_key: str | None = None
    azure_speech_region: str = "koreacentral"
    azure_speech_language: str = "en-US"
    openai_feedback_model: str = "gpt-5-mini"
    openai_stt_model: str = "whisper-1"

    # AI 서버 (ai_schemas.py 계약)
    callback_token: str | None = None  # 콜백 X-AI-Callback-Token 헤더
    analysis_timeout_sec: float = 60
    llm_timeout_sec: float = 25
    enable_demo: bool = True  # /demo 시연 화면 (배포 시 false)

    # 지표 기준값 — 하드코딩 금지 (backend/CLAUDE.md)
    hesitation_gap_sec: float = 3.0
    mattr_window: int = 25
    filler_like_gap_sec: float = 0.3
    long_pause_sec: float = 2.0  # 계약 Metrics.long_pause_count 기준
    filler_words: list[str] = ["um", "uh", "er", "ah", "erm", "hmm"]
    min_speech_sec: float = 10.0


@lru_cache
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache
from typing import Literal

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
    # .env의 키를 S3 접속에 쓴다. 비우면 boto3 기본 위치(~/.aws/credentials 등)를 찾는다
    aws_access_key_id: str | None = None
    aws_secret_access_key: str | None = None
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
    azure_enabled: bool = False  # Azure 발음 평가 STT. 꺼지면 OpenAI 받아쓰기만 쓴다
    # 모델 기본값 — 후보 목록은 core/models.yaml (목록 밖 값이면 시작 시 오류)
    openai_feedback_model: str = "gpt-5-mini"
    openai_stt_model: str = "gpt-4o-mini-transcribe"
    openai_stt_fallback_model: str = "whisper-1"
    # 필러(um, uh)를 지우지 않게 유도하는 받아쓰기 힌트
    stt_prompt: str = "Umm, let me think like, hmm... Okay, so, uh, I usually, um, go there."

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

    # 시간 지표 출처: vad = 음성 파일 말소리 구간(받아쓰기 모델과 무관), words = 단어 시각
    timing_source: Literal["vad", "words"] = "vad"
    vad_frame_ms: int = 30
    vad_margin_db: float = 12.0  # 바닥 잡음(하위 10% 프레임) + margin 이상이면 말소리
    vad_floor_dbfs: float = -50.0  # 이보다 작은 소리는 말소리로 보지 않음
    vad_merge_gap_ms: int = 150  # 이보다 짧은 틈은 말소리로 메움
    vad_min_speech_ms: int = 100  # 이보다 짧은 소리는 잡음으로 버림


@lru_cache
def get_settings() -> Settings:
    return Settings()

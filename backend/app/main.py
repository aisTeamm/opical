"""API Lambda 진입점. 로컬: uv run uvicorn app.main:app --reload --port 8000"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum

from app.errors import register_error_handlers
from app.routers import auth, health, users
from core.config import get_settings
from core.schemas.common import ErrorResponse

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="OpicAL API",
        version="0.1.0",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}},
    )
    # 배포는 같은 도메인(CloudFront /api/*)이라 CORS가 필요 없지만, 로컬 직접 호출용으로 둔다
    if settings.env == "local":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.allowed_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    register_error_handlers(app)
    for r in (health.router, auth.router, users.router):
        app.include_router(r, prefix=API_PREFIX)
    return app


app = create_app()
handler = Mangum(app, lifespan="off")

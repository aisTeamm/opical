"""API 진입점. 실행: uv run uvicorn app.main:app --reload --port 8000"""

from fastapi import FastAPI

from app.errors import register_error_handlers
from app.routers import (
    attempts,
    auth,
    exams,
    expressions,
    health,
    home,
    internal,
    practice,
    recordings,
    records,
    studies,
    users,
)
from core.schemas.common import ErrorResponse

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    # 프론트는 Vite 프록시(/api → :8000)로 같은 출처에서 부르므로 CORS 설정이 필요 없다
    app = FastAPI(
        title="OpicAL API",
        version="0.1.0",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        responses={400: {"model": ErrorResponse}, 401: {"model": ErrorResponse}},
    )
    register_error_handlers(app)
    routers = (
        health,
        auth,
        users,
        exams,
        home,
        practice,
        attempts,
        expressions,
        records,
        recordings,
        studies,
        internal,
    )
    for m in routers:
        app.include_router(m.router, prefix=API_PREFIX)
    return app


app = create_app()

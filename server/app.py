"""AI 서버 (ai_schemas.py 계약) + 시연 데모.
실행 (ai_part/에서): uv run uvicorn server.app:app --port 8000
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core.config import get_settings
from demo.router import router as demo_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

STATIC_DIR = Path(__file__).parents[1] / "demo" / "static"

app = FastAPI(title="OpicAL AI")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


if get_settings().enable_demo:
    app.include_router(demo_router)
    app.mount("/demo/static", StaticFiles(directory=STATIC_DIR), name="demo-static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

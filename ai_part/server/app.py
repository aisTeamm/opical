"""AI 서버 (ai_schemas.py 계약) + 시연 데모.
실행 (ai_part/에서): uv run uvicorn server.app:app --port 8000
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from ai_schemas import AnalyzeAccepted, AnalyzeRequest
from core.config import get_settings
from demo.router import router as demo_router
from server.jobs import JobRunner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

STATIC_DIR = Path(__file__).parents[1] / "demo" / "static"

app = FastAPI(title="OpicAL AI")
runner = JobRunner()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ai/analyze", status_code=202)
def ai_analyze(req: AnalyzeRequest) -> AnalyzeAccepted:
    """접수만 하고 바로 응답한다. 결과는 callback_url로 보낸다. 중복 요청도 같은 응답 (멱등)."""
    runner.submit(req)
    return AnalyzeAccepted(job_id=req.job_id)


if get_settings().enable_demo:
    app.include_router(demo_router)
    app.mount("/demo/static", StaticFiles(directory=STATIC_DIR), name="demo-static")

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

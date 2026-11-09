"""시연 데모 API (/demo). 분석 코어를 직접 호출하고 결과를 SSE로 흘려보낸다."""

import asyncio
import json
import logging
import shutil
import tempfile
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any, BinaryIO
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, StreamingResponse

from ai_schemas import AnalyzeContext, AudioFormat, Question
from core.config import get_settings
from core.model_catalog import load_catalog
from demo.models import models_view
from demo.samples_store import SAMPLES_DIR, load_sample, questions, sample_ids
from worker.analysis import analyze
from worker.stt.raw import from_raw, from_sample

log = logging.getLogger(__name__)

router = APIRouter(prefix="/demo")

DEMO_CONTEXT = AnalyzeContext(self_level=3)
ALLOWED_EXT = {f.value for f in AudioFormat}
MAX_STT_RAW_BYTES = 900 * 1024  # 폼 텍스트 필드 상한(1MB, Starlette)보다 작게

run_analysis = analyze  # 테스트에서 교체


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.get("/api/questions")
def list_questions() -> list[Question]:
    return list(questions().values())


@router.get("/api/samples")
def list_samples() -> list[dict[str, Any]]:
    out = []
    for sid in sample_ids():
        s = load_sample(sid)
        if s is None:
            continue
        result = s["payload"].get("result") or {}
        out.append(
            {
                "id": sid,
                "label": s.get("label", sid),
                "question_id": s.get("question_id"),
                "level": (result.get("evaluation") or {}).get("estimated_level"),
            }
        )
    return out


@router.get("/api/samples/{sample_id}")
def get_sample(sample_id: str) -> dict[str, Any]:
    s = load_sample(sample_id)
    if s is None:
        raise HTTPException(404, detail="sample not found")
    payload = s["payload"]
    meta = payload.get("meta") or {}
    return {
        "sample": True,
        "question_id": s.get("question_id"),
        "payload": payload,
        "grade_evidence": s.get("grade_evidence", []),
        "stt_raw": from_sample(s),  # 다시 평가용
        "models": {"stt": meta.get("stt_provider"), "llm": meta.get("llm_model")},
    }


@router.get("/api/models")
def list_models() -> dict[str, Any]:
    return models_view(get_settings())


@router.get("/samples/{sample_id}.wav")
def sample_audio(sample_id: str) -> FileResponse:
    if load_sample(sample_id) is None or not (SAMPLES_DIR / f"{sample_id}.wav").is_file():
        raise HTTPException(404, detail="sample not found")
    return FileResponse(SAMPLES_DIR / f"{sample_id}.wav", media_type="audio/wav")


@router.post("/api/analyze")
async def analyze_upload(
    question_id: str = Form(...),
    audio: UploadFile = File(...),
    stt_model: str | None = Form(None),
    llm_model: str | None = Form(None),
    stt_raw: str | None = Form(None),
) -> StreamingResponse:
    question = questions().get(question_id)
    if question is None:
        raise HTTPException(400, detail="unknown_question")
    ext = Path(audio.filename or "").suffix.lower().lstrip(".")
    if ext not in ALLOWED_EXT:
        raise HTTPException(400, detail="unsupported_format")
    catalog = load_catalog()
    if (stt_model and not catalog.get("stt", stt_model)) or (
        llm_model and not catalog.get("llm", llm_model)
    ):
        raise HTTPException(400, detail="unknown_model")
    raw = _parse_stt_raw(stt_raw) if stt_raw else None

    tmpdir = Path(tempfile.mkdtemp(prefix="opical-demo-"))
    path = tmpdir / f"upload.{ext}"
    if not await run_in_threadpool(_save_upload, audio.file, path, get_settings().max_upload_bytes):
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise HTTPException(400, detail="file_too_large")

    options = {"stt_model": stt_model, "llm_model": llm_model, "stt_raw": raw}
    return StreamingResponse(
        _stream(path, tmpdir, question, options),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _parse_stt_raw(text: str) -> dict[str, Any]:
    """다시 평가용 받아쓰기 원본 검증 — 크기·JSON·엔진·형식."""
    if len(text.encode()) > MAX_STT_RAW_BYTES:
        raise HTTPException(400, detail="invalid_stt_raw")
    try:
        raw = json.loads(text)
        from_raw(raw, load_catalog())
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, detail="invalid_stt_raw") from e
    return raw


def _save_upload(src: BinaryIO, path: Path, limit: int) -> bool:
    """limit 바이트까지만 저장한다. 넘으면 False."""
    size = 0
    with open(path, "wb") as f:
        while chunk := src.read(1 << 20):
            size += len(chunk)
            if size > limit:
                return False
            f.write(chunk)
    return True


async def _stream(
    path: Path, tmpdir: Path, question: Question, options: dict[str, Any]
) -> AsyncIterator[str]:
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[tuple[str, dict[str, Any]]] = asyncio.Queue()
    job_id = f"demo-{uuid4().hex[:12]}"
    reused = options["stt_raw"] is not None

    def on_stage(name: str) -> None:
        data: dict[str, Any] = {"stage": name}
        if name == "stt" and reused:
            data["reused"] = True
        loop.call_soon_threadsafe(queue.put_nowait, ("stage", data))

    fut = loop.run_in_executor(
        None,
        lambda: run_analysis(
            path, question, DEMO_CONTEXT, job_id=job_id, on_stage=on_stage, **options
        ),
    )
    try:
        while True:
            getter = asyncio.ensure_future(queue.get())
            done, _ = await asyncio.wait({getter, fut}, return_when=asyncio.FIRST_COMPLETED)
            if getter in done:
                yield _sse(*getter.result())
                continue
            getter.cancel()
            while not queue.empty():
                yield _sse(*queue.get_nowait())
            break
        try:
            out = fut.result()
        except Exception as e:
            log.error("job=%s demo analysis crashed: %s", job_id, type(e).__name__)
            yield _sse("error", {"message": "분석 중 오류가 발생했습니다."})
            return
        yield _sse(
            "result",
            {
                "sample": False,
                "payload": out.payload.model_dump(mode="json"),
                "grade_evidence": out.grade_evidence,
                "stt_raw": out.stt_raw,
                "models": out.models,
                "timings_ms": out.timings_ms,
            },
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

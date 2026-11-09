import json
import shutil
import threading
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

import server.app as server_app
from ai_schemas import AnalyzeRequest, CallbackPayload, ErrorCode
from core.config import get_settings
from server.callback import TOKEN_HEADER, send_callback
from server.jobs import AudioNotFound, JobRunner
from tests.conftest import azure_result
from worker.analysis import analyze, failed_payload

REQUEST = {
    "job_id": "job-1",
    "attempt": 1,
    "audio": {"bucket": "opical-audio-local", "key": "answers/a1.wav", "format": "wav"},
    "question": {"id": "q3", "text": "Tell me about a trip.", "type": "past_experience"},
    "context": {"self_level": 3},
    "callback_url": "http://backend.local/internal/ai/callback",
    "requested_at": "2026-11-08T12:00:00Z",
}


def request(**kw) -> AnalyzeRequest:  # type: ignore[no-untyped-def]
    return AnalyzeRequest.model_validate({**REQUEST, **kw})


@pytest.fixture
def fake_analyze(llm_ok):  # type: ignore[no-untyped-def]
    def run(path, question, context, **kw):  # type: ignore[no-untyped-def]
        return analyze(
            path, question, context, stt_azure=lambda *_: azure_result(),
            stt_whisper=lambda *_: None, llm=llm_ok, **kw,
        )

    return run


class Collector:
    def __init__(self) -> None:
        self.calls: list[tuple[str, CallbackPayload, str | None]] = []

    def __call__(self, url: str, payload: CallbackPayload, token: str | None) -> bool:
        # 백엔드가 받는 것과 같은 방식으로 계약 검증
        CallbackPayload.model_validate_json(payload.model_dump_json())
        self.calls.append((url, payload, token))
        return True


def copier(src: Path):  # type: ignore[no-untyped-def]
    return lambda bucket, key, dest, s: shutil.copyfile(src, dest)


def test_done_callback(wav_file: Path, fake_analyze) -> None:  # type: ignore[no-untyped-def]
    cb = Collector()
    r = JobRunner(analyze_fn=fake_analyze, download_fn=copier(wav_file), callback_fn=cb)
    assert r.submit(request()) is True
    r.shutdown()
    [(url, payload, _)] = cb.calls
    assert url == REQUEST["callback_url"]
    assert payload.status == "done" and payload.job_id == "job-1" and payload.attempt == 1


def test_audio_not_found(fake_analyze) -> None:  # type: ignore[no-untyped-def]
    def missing(*_: object) -> None:
        raise AudioNotFound("k")

    cb = Collector()
    r = JobRunner(analyze_fn=fake_analyze, download_fn=missing, callback_fn=cb)
    r.submit(request())
    r.shutdown()
    p = cb.calls[0][1]
    assert p.status == "failed" and p.error.code == ErrorCode.AUDIO_NOT_FOUND
    assert p.error.retryable is False


def test_download_error_is_internal(fake_analyze) -> None:  # type: ignore[no-untyped-def]
    def broken(*_: object) -> None:
        raise ConnectionError("s3 down")

    cb = Collector()
    r = JobRunner(analyze_fn=fake_analyze, download_fn=broken, callback_fn=cb)
    r.submit(request())
    r.shutdown()
    assert cb.calls[0][1].error.code == ErrorCode.INTERNAL


def test_duplicate_in_progress_is_ignored(wav_file: Path, fake_analyze) -> None:  # type: ignore[no-untyped-def]
    gate = threading.Event()

    def slow(bucket, key, dest, s):  # type: ignore[no-untyped-def]
        gate.wait(5)
        shutil.copyfile(wav_file, dest)

    cb = Collector()
    r = JobRunner(analyze_fn=fake_analyze, download_fn=slow, callback_fn=cb)
    assert r.submit(request()) is True
    assert r.submit(request()) is False  # 진행 중 중복
    assert r.submit(request(attempt=2)) is True  # 재시도 번호가 다르면 새 작업
    gate.set()
    r.shutdown()
    assert sorted(p.attempt for _, p, _ in cb.calls) == [1, 2]


def test_token_passed_to_callback(wav_file: Path, fake_analyze) -> None:  # type: ignore[no-untyped-def]
    cb = Collector()
    s = get_settings().model_copy(update={"callback_token": "tok"})
    r = JobRunner(s, analyze_fn=fake_analyze, download_fn=copier(wav_file), callback_fn=cb)
    r.submit(request())
    r.shutdown()
    assert cb.calls[0][2] == "tok"


# --- 콜백 전송 ---


def _payload() -> CallbackPayload:
    return failed_payload("job-1", 1, ErrorCode.TIMEOUT, datetime.now(UTC))


def test_callback_retries_then_succeeds() -> None:
    seen: list[httpx.Request] = []
    codes = iter([503, 502, 200])

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(next(codes))

    sleeps: list[float] = []
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        ok = send_callback("http://b/cb", _payload(), "tok", client=c, sleep=sleeps.append)
    assert ok is True
    assert len(seen) == 3 and sleeps == [1.0, 2.0]
    assert seen[0].headers[TOKEN_HEADER] == "tok"
    CallbackPayload.model_validate(json.loads(seen[0].content))


def test_callback_gives_up_after_three_retries() -> None:
    calls = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(req)
        raise httpx.ConnectError("refused")

    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        ok = send_callback("http://b/cb", _payload(), None, client=c, sleep=lambda _: None)
    assert ok is False and len(calls) == 4
    assert TOKEN_HEADER not in calls[0].headers


# --- 엔드포인트 ---


def test_endpoint_accepts_and_returns_202(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    submitted: list[AnalyzeRequest] = []

    class FakeRunner:
        def submit(self, req: AnalyzeRequest) -> bool:
            submitted.append(req)
            return True

    monkeypatch.setattr(server_app, "runner", FakeRunner())
    r = TestClient(server_app.app).post("/ai/analyze", json=REQUEST)
    assert r.status_code == 202
    assert r.json() == {"job_id": "job-1", "accepted": True}
    assert submitted[0].audio.key == "answers/a1.wav"


def test_endpoint_rejects_invalid_request() -> None:
    bad = {**REQUEST, "context": {"self_level": 9}}
    assert TestClient(server_app.app).post("/ai/analyze", json=bad).status_code == 422

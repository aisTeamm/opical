import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo.router as router
import demo.samples_store as store
from core.config import get_settings
from server.app import app
from tests.conftest import azure_result
from worker.analysis import analyze

client = TestClient(app)


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.split("\n"))
        events.append((lines["event"], json.loads(lines["data"])))
    return events


@pytest.fixture
def fake_core(monkeypatch, llm_ok):  # type: ignore[no-untyped-def]
    def run(path, question, context, **kw):  # type: ignore[no-untyped-def]
        return analyze(
            path, question, context, stt_azure=lambda *_: azure_result(),
            stt_whisper=lambda *_: None, llm=llm_ok, **kw,
        )

    monkeypatch.setattr(router, "run_analysis", run)


def post(wav: Path, question_id: str = "q1", name: str = "recording.wav"):  # type: ignore[no-untyped-def]
    with open(wav, "rb") as f:
        return client.post(
            "/demo/api/analyze", data={"question_id": question_id}, files={"audio": (name, f)}
        )


def test_questions() -> None:
    qs = client.get("/demo/api/questions").json()
    assert len(qs) == 5
    assert len({q["type"] for q in qs}) == 5


def test_index_served() -> None:
    r = client.get("/")
    assert r.status_code == 200 and "OpicAL" in r.text


def test_analyze_stream_order(wav_file: Path, fake_core) -> None:  # type: ignore[no-untyped-def]
    r = post(wav_file)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(r.text)
    assert [e for e, _ in events] == ["stage"] * 4 + ["result"]
    assert [d["stage"] for e, d in events if e == "stage"] == ["convert", "stt", "metrics", "llm"]
    result = events[-1][1]
    assert result["sample"] is False
    assert result["payload"]["status"] == "done"
    assert result["grade_evidence"]


def test_no_secrets_in_response(wav_file: Path, fake_core, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    s = get_settings()
    monkeypatch.setattr(s, "openai_api_key", "sk-test-SECRET")
    monkeypatch.setattr(s, "azure_speech_key", "AZ-SECRET")
    r = post(wav_file)
    assert "SECRET" not in r.text


# --- US2: 업로드 검증 ---


@pytest.mark.parametrize(
    ("kw", "detail"),
    [
        ({"name": "notes.txt"}, "unsupported_format"),
        ({"name": "song.mp3"}, "unsupported_format"),
        ({"question_id": "q9"}, "unknown_question"),
    ],
)
def test_upload_validation(wav_file: Path, kw, detail) -> None:  # type: ignore[no-untyped-def]
    r = post(wav_file, **kw)
    assert r.status_code == 400
    assert r.json()["detail"] == detail


def test_upload_too_large(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 10)
    big = tmp_path / "big.wav"
    big.write_bytes(b"x" * 100)
    r = post(big)
    assert r.status_code == 400 and r.json()["detail"] == "file_too_large"


# --- US3: 샘플 ---


@pytest.fixture
def sample_dir(tmp_path: Path, monkeypatch, wav_file: Path, fake_core):  # type: ignore[no-untyped-def]
    monkeypatch.setattr(store, "SAMPLES_DIR", tmp_path)
    monkeypatch.setattr(router, "SAMPLES_DIR", tmp_path)
    payload = parse_sse(post(wav_file).text)[-1][1]
    store.save_sample(
        "sample_im",
        {
            "id": "sample_im",
            "label": "중간 답변",
            "question_id": "q1",
            "payload": payload["payload"],
            "grade_evidence": payload["grade_evidence"],
            "azure_raw": [{"secret": "raw"}],
        },
    )
    (tmp_path / "sample_im.wav").write_bytes(wav_file.read_bytes())
    return tmp_path


def test_samples_list(sample_dir) -> None:  # type: ignore[no-untyped-def]
    [s] = client.get("/demo/api/samples").json()
    assert s["id"] == "sample_im" and s["label"] == "중간 답변" and s["level"]


def test_sample_detail_hides_raw(sample_dir) -> None:  # type: ignore[no-untyped-def]
    from ai_schemas import CallbackPayload

    r = client.get("/demo/api/samples/sample_im")
    body = r.json()
    assert body["sample"] is True
    assert "azure_raw" not in body and "secret" not in r.text
    CallbackPayload.model_validate(body["payload"])


def test_sample_audio_and_404(sample_dir) -> None:  # type: ignore[no-untyped-def]
    assert client.get("/demo/samples/sample_im.wav").status_code == 200
    assert client.get("/demo/api/samples/nope").status_code == 404
    assert client.get("/demo/api/samples/..%2Fsecret").status_code == 404

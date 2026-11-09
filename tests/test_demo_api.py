import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo.models as demo_models
import demo.router as router
import demo.samples_store as store
from ai_schemas import CallbackPayload
from core.config import get_settings
from server.app import app
from tests.conftest import openai_result
from worker.analysis import analyze

client = TestClient(app)


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.split("\n"))
        events.append((lines["event"], json.loads(lines["data"])))
    return events


@pytest.fixture
def calls() -> list[dict]:
    return []


@pytest.fixture
def fake_core(monkeypatch, llm_ok, calls):  # type: ignore[no-untyped-def]
    def stt(wav, model, s):  # type: ignore[no-untyped-def]
        calls.append({"stt": model.id})
        return openai_result(model.id)

    def run(path, question, context, **kw):  # type: ignore[no-untyped-def]
        calls.append({"options": {k: kw.get(k) for k in ("stt_model", "llm_model", "stt_raw")}})
        return analyze(path, question, context, stt_openai=stt, llm=llm_ok, **kw)

    monkeypatch.setattr(router, "run_analysis", run)


def post(wav: Path, question_id: str = "q1", name: str = "recording.wav", **form):  # type: ignore[no-untyped-def]
    with open(wav, "rb") as f:
        return client.post(
            "/demo/api/analyze",
            data={"question_id": question_id, **form},
            files={"audio": (name, f)},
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
    assert result["models"]["stt"] == "openai:gpt-4o-mini-transcribe"
    assert result["models"]["llm"] == "gpt-5-mini"
    assert set(result["timings_ms"]) == {"convert", "stt", "metrics", "llm"}
    assert result["stt_raw"]["engine"] == "openai:gpt-4o-mini-transcribe"


def test_no_secrets_in_response(wav_file: Path, fake_core, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    s = get_settings()
    monkeypatch.setattr(s, "openai_api_key", "sk-test-SECRET")
    monkeypatch.setattr(s, "azure_speech_key", "AZ-SECRET")
    demo_models.clear_cache()
    monkeypatch.setattr(demo_models, "_fetch_ids", lambda s: None)
    assert "SECRET" not in post(wav_file).text
    assert "SECRET" not in client.get("/demo/api/models").text


# --- US2: 모델 선택 ---


def test_models_view_with_availability(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    demo_models.clear_cache()
    monkeypatch.setattr(demo_models, "_fetch_ids", lambda s: {"gpt-5-mini", "whisper-1"})
    body = client.get("/demo/api/models").json()
    assert body["verified"] is True
    assert body["pronunciation_enabled"] is False
    assert body["defaults"] == {"stt": "gpt-4o-mini-transcribe", "llm": "gpt-5-mini"}
    avail = {m["id"]: m["available"] for m in body["stt"] + body["llm"]}
    assert avail["gpt-5-mini"] is True and avail["gpt-5"] is False
    assert avail["whisper-1"] is True and avail["gpt-4o-transcribe"] is False
    assert next(m for m in body["stt"] if m["id"] == "whisper-1")["word_timestamps"] is True


def test_models_view_unverified(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    demo_models.clear_cache()
    monkeypatch.setattr(demo_models, "_fetch_ids", lambda s: None)
    body = client.get("/demo/api/models").json()
    assert body["verified"] is False
    assert all(m["available"] is None for m in body["stt"] + body["llm"])


def test_models_list_is_cached(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    demo_models.clear_cache()
    n = []
    monkeypatch.setattr(demo_models, "_fetch_ids", lambda s: n.append(1) or {"gpt-5"})
    client.get("/demo/api/models")
    client.get("/demo/api/models")
    assert len(n) == 1


def test_selected_models_passed(wav_file: Path, fake_core, calls) -> None:  # type: ignore[no-untyped-def]
    r = post(wav_file, stt_model="gpt-4o-transcribe", llm_model="gpt-5-nano")
    result = parse_sse(r.text)[-1][1]
    assert calls[0]["options"]["stt_model"] == "gpt-4o-transcribe"
    assert {"stt": "gpt-4o-transcribe"} in calls
    assert result["payload"]["meta"]["llm_model"] == "gpt-5-nano"


@pytest.mark.parametrize(
    "form", [{"stt_model": "gpt-99"}, {"llm_model": "gpt-99"}, {"llm_model": "whisper-1"}]
)
def test_unknown_model_rejected(wav_file: Path, fake_core, calls, form) -> None:  # type: ignore[no-untyped-def]
    r = post(wav_file, **form)
    assert r.status_code == 400 and r.json()["detail"] == "unknown_model"
    assert calls == []


# --- US3: 다시 평가 ---


def test_reevaluate_reuses_stt(wav_file: Path, fake_core, calls) -> None:  # type: ignore[no-untyped-def]
    first = parse_sse(post(wav_file).text)[-1][1]
    calls.clear()
    r = post(wav_file, llm_model="gpt-5", stt_raw=json.dumps(first["stt_raw"]))
    events = parse_sse(r.text)
    assert ("stage", {"stage": "stt", "reused": True}) in events
    again = events[-1][1]
    assert not any("stt" in c for c in calls)  # 받아쓰기 미호출
    assert again["models"]["stt_reused"] is True
    assert again["payload"]["meta"]["llm_model"] == "gpt-5"
    a, b = first["payload"]["result"], again["payload"]["result"]
    assert a["metrics"] == b["metrics"]
    assert a["evaluation"]["estimated_level"] == b["evaluation"]["estimated_level"]


@pytest.mark.parametrize(
    "raw",
    [
        "not json",
        json.dumps({"engine": "openai:gpt-99", "data": {}}),
        json.dumps({"engine": "azure", "data": "x"}),
        json.dumps({"engine": "openai:whisper-1", "data": {"text": "x" * (950 * 1024)}}),
    ],
)
def test_invalid_stt_raw(wav_file: Path, fake_core, raw) -> None:  # type: ignore[no-untyped-def]
    r = post(wav_file, stt_raw=raw)
    assert r.status_code == 400 and r.json()["detail"] == "invalid_stt_raw"


# --- 업로드 검증 ---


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


# --- 샘플 ---


@pytest.fixture
def sample_dir(tmp_path: Path, monkeypatch, wav_file: Path, fake_core):  # type: ignore[no-untyped-def]
    monkeypatch.setattr(store, "SAMPLES_DIR", tmp_path)
    monkeypatch.setattr(router, "SAMPLES_DIR", tmp_path)
    result = parse_sse(post(wav_file).text)[-1][1]
    seg = {"NBest": [{"Display": "Hi.", "Words": []}]}
    store.save_sample(
        "sample_im",
        {
            "id": "sample_im",
            "label": "중간 답변",
            "question_id": "q1",
            "payload": result["payload"],
            "grade_evidence": result["grade_evidence"],
            "azure_raw": [seg],  # 001 형식 샘플
        },
    )
    (tmp_path / "sample_im.wav").write_bytes(wav_file.read_bytes())
    return tmp_path


def test_samples_list(sample_dir) -> None:  # type: ignore[no-untyped-def]
    [s] = client.get("/demo/api/samples").json()
    assert s["id"] == "sample_im" and s["label"] == "중간 답변" and s["level"]


def test_sample_detail_has_stt_raw(sample_dir) -> None:  # type: ignore[no-untyped-def]
    body = client.get("/demo/api/samples/sample_im").json()
    assert body["sample"] is True
    assert body["stt_raw"]["engine"] == "azure"  # 001 azure_raw → stt_raw 변환
    assert body["models"]["llm"] == "gpt-5-mini"
    CallbackPayload.model_validate(body["payload"])


def test_sample_audio_and_404(sample_dir) -> None:  # type: ignore[no-untyped-def]
    assert client.get("/demo/samples/sample_im.wav").status_code == 200
    assert client.get("/demo/api/samples/nope").status_code == 404
    assert client.get("/demo/api/samples/..%2Fsecret").status_code == 404

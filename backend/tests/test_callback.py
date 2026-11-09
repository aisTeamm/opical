"""콜백 인증과 계약 검사 (DB를 쓰지 않는 부분만)."""

from fastapi.testclient import TestClient

from app.main import app
from app.routers.internal import CALLBACK_HEADER
from mock_ai import make_result

client = TestClient(app)
URL = "/api/v1/internal/ai/callback"


def test_callback_rejects_wrong_secret() -> None:
    res = client.post(URL, json={}, headers={CALLBACK_HEADER: "nope"})
    assert res.status_code == 401


def test_callback_rejects_invalid_payload() -> None:
    from core.config import get_settings

    res = client.post(
        URL, json={"job_id": "x"}, headers={CALLBACK_HEADER: get_settings().callback_token}
    )
    assert res.status_code == 400


def test_mock_result_follows_contract() -> None:
    r = make_result("exp_gym_01", 30)
    assert r.metrics.filler_count == 1
    assert r.metrics.long_pause_count == 1
    assert r.corrections[0].original == "run"
    assert "..." not in r.transcript.text


def test_mock_result_improves_on_retry() -> None:
    first, second, third = (make_result("rout_cafe_01", 30, n) for n in (1, 2, 3))
    assert (first.metrics.filler_count, len(first.corrections)) == (1, 1)
    assert (second.metrics.filler_count, len(second.corrections)) == (0, 1)
    assert (third.metrics.filler_count, len(third.corrections)) == (0, 0)
    assert "two hours" in third.transcript.text

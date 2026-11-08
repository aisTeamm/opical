from fastapi.testclient import TestClient

from app.main import app
from app.services.auth import issue_token, read_token

client = TestClient(app)


def test_health() -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_validation_error_format() -> None:
    res = client.post("/api/v1/auth/kakao", json={})
    assert res.status_code == 400
    body = res.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"]["field"] == "code"


def test_me_requires_token() -> None:
    res = client.get("/api/v1/me")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "UNAUTHORIZED"


def test_token_roundtrip() -> None:
    assert read_token(issue_token(42)) == 42
    res = client.get("/api/v1/me", headers={"Authorization": "Bearer broken"})
    assert res.status_code == 401

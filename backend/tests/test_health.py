from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health() -> None:
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_validation_error_format() -> None:
    """docs/API.md §0-1 에러 형식."""
    res = client.post("/api/v1/auth/login", json={"email": "not-an-email", "password": "x"})
    assert res.status_code == 400
    body = res.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"]["field"] == "email"


def test_not_implemented_stub() -> None:
    res = client.get("/api/v1/users/me")
    assert res.status_code == 501
    assert res.json()["error"]["code"] == "NOT_IMPLEMENTED"

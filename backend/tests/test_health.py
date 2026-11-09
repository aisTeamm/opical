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


def test_profile_validation() -> None:
    import pytest
    from pydantic import ValidationError

    from core.schemas.profile import ProfileIn

    ok = {"target_level": "IH", "exam_date": None, "self_level": 4}
    assert ProfileIn(**ok, survey_topics=["카페", "헬스", "국내 여행"])
    with pytest.raises(ValidationError):  # 3개 미만
        ProfileIn(**ok, survey_topics=["카페", "헬스"])
    with pytest.raises(ValidationError):  # 목록에 없는 주제
        ProfileIn(**ok, survey_topics=["카페", "헬스", "게임"])


def test_record_note_prefers_first_weakness() -> None:
    from app.routers.records import _note

    assert (
        _note({"evaluation": {"summary": "요약", "weaknesses": ["고칠 점 1", "고칠 점 2"]}})
        == "고칠 점 1"
    )
    assert _note({"evaluation": {"summary": "요약", "weaknesses": []}}) == "요약"
    assert _note({}) == ""

from urllib.parse import urlparse

from app.services import storage
from core.config import get_settings


def test_presign_upload_uses_regional_host_and_wav(monkeypatch) -> None:
    s = get_settings()
    monkeypatch.setattr(s, "aws_access_key_id", "AKIATEST")
    monkeypatch.setattr(s, "aws_secret_access_key", "secret")
    key = storage.recording_key(7, "att_abc")
    url = urlparse(storage.presign_upload(key))

    assert key == "recordings/7/att_abc.wav"
    assert url.netloc == f"{s.s3_audio_bucket}.s3.{s.aws_region}.amazonaws.com"
    assert url.path == "/recordings/7/att_abc.wav"
    # 서명에 Content-Type이 들어가야 다른 형식 업로드가 막힌다
    assert "content-type" in url.query.lower()

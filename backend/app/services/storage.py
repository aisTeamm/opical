"""S3 녹음 저장소. 프론트는 presigned URL로 S3에 직접 올리고, AI 서버는 같은 버킷에서 읽는다."""

import boto3
from botocore.config import Config

from core.config import get_settings

WAV = "audio/wav"


def recording_key(user_id: int, attempt_id: str) -> str:
    return f"recordings/{user_id}/{attempt_id}.wav"


def _client():  # boto3 클라이언트 타입은 동적으로 만들어진다
    s = get_settings()
    return boto3.client(
        "s3",
        region_name=s.aws_region,
        aws_access_key_id=s.aws_access_key_id or None,
        aws_secret_access_key=s.aws_secret_access_key or None,
        # 리전 주소(bucket.s3.ap-northeast-2.amazonaws.com)로 만들어야 리다이렉트 없이 CORS가 통한다
        config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}),
    )


def delete_recording(key: str) -> None:
    _client().delete_object(Bucket=get_settings().s3_audio_bucket, Key=key)


def presign_download(key: str) -> str:
    s = get_settings()
    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": s.s3_audio_bucket, "Key": key},
        ExpiresIn=s.playback_url_ttl_sec,
    )


def presign_upload(key: str) -> str:
    s = get_settings()
    return _client().generate_presigned_url(
        "put_object",
        Params={"Bucket": s.s3_audio_bucket, "Key": key, "ContentType": WAV},
        ExpiresIn=s.upload_url_ttl_sec,
    )

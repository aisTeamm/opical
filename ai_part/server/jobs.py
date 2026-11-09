"""/ai/analyze 백그라운드 실행: S3 다운로드 → 분석 → 콜백. 결과는 저장하지 않는다."""

import logging
import tempfile
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from ai_schemas import AnalyzeRequest, CallbackPayload, ErrorCode
from core.config import Settings, get_settings
from server.callback import send_callback
from worker.analysis import analyze, failed_payload

log = logging.getLogger(__name__)


class AudioNotFound(Exception):
    """→ ErrorCode.AUDIO_NOT_FOUND"""


def s3_download(bucket: str, key: str, dest: Path, s: Settings) -> None:
    import boto3
    from botocore.exceptions import ClientError

    client = boto3.client(
        "s3",
        region_name=s.aws_region,
        endpoint_url=s.aws_endpoint_url,
        aws_access_key_id=s.aws_access_key_id,
        aws_secret_access_key=s.aws_secret_access_key,
    )
    try:
        client.download_file(bucket, key, str(dest))
    except ClientError as e:
        if e.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NoSuchBucket"):
            raise AudioNotFound(key) from e
        raise


DownloadFn = Callable[[str, str, Path, Settings], None]
CallbackFn = Callable[[str, CallbackPayload, str | None], bool]


class JobRunner:
    def __init__(
        self,
        settings: Settings | None = None,
        *,
        analyze_fn: Callable[..., object] = analyze,
        download_fn: DownloadFn = s3_download,
        callback_fn: CallbackFn = send_callback,
        max_workers: int = 2,
    ) -> None:
        self.s = settings or get_settings()
        self._analyze = analyze_fn
        self._download = download_fn
        self._callback = callback_fn
        self._pool = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="ai-job")
        self._active: set[tuple[str, int]] = set()
        self._lock = threading.Lock()

    def submit(self, req: AnalyzeRequest) -> bool:
        """접수하면 True. 같은 (job_id, attempt)가 진행 중이면 False (중복 분석 안 함)."""
        key = (req.job_id, req.attempt)
        with self._lock:
            if key in self._active:
                log.info("duplicate request ignored job=%s attempt=%s", *key)
                return False
            self._active.add(key)
        self._pool.submit(self._run, req)
        return True

    def shutdown(self) -> None:
        self._pool.shutdown(wait=True)

    def _run(self, req: AnalyzeRequest) -> None:
        started_at = datetime.now(UTC)
        try:
            payload = self._process(req, started_at)
            self._callback(str(req.callback_url), payload, self.s.callback_token)
        except Exception as e:
            log.error("job=%s runner error: %s", req.job_id, type(e).__name__)
        finally:
            with self._lock:
                self._active.discard((req.job_id, req.attempt))

    def _process(self, req: AnalyzeRequest, started_at: datetime) -> CallbackPayload:
        with tempfile.TemporaryDirectory(prefix="opical-job-") as tmp:
            path = Path(tmp) / f"input.{req.audio.format.value}"
            try:
                self._download(req.audio.bucket, req.audio.key, path, self.s)
            except AudioNotFound:
                code = ErrorCode.AUDIO_NOT_FOUND
            except Exception as e:
                log.error("job=%s download error: %s", req.job_id, type(e).__name__)
                code = ErrorCode.INTERNAL
            else:
                out = self._analyze(
                    path, req.question, req.context,
                    job_id=req.job_id, attempt=req.attempt, settings=self.s,
                )
                return out.payload  # type: ignore[attr-defined]
            return failed_payload(req.job_id, req.attempt, code, started_at)

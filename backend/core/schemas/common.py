from typing import Any

from pydantic import BaseModel


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ErrorResponse(BaseModel):
    """docs/API.md §0-1 공통 에러 형식."""

    error: ErrorBody


class HealthResponse(BaseModel):
    status: str
    env: str

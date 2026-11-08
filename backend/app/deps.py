"""라우터 공통 의존성."""

from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.errors import AppError
from app.services.auth import read_token
from core.db import get_session
from core.models import User

DB = Annotated[Session, Depends(get_session)]


def current_user(db: DB, authorization: Annotated[str | None, Header()] = None) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError(401, "UNAUTHORIZED", "로그인이 필요해요")
    user = db.get(User, read_token(authorization.removeprefix("Bearer ")))
    if user is None:
        raise AppError(401, "UNAUTHORIZED", "다시 로그인해 주세요")
    return user


CurrentUser = Annotated[User, Depends(current_user)]

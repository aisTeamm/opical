"""DB 엔진/세션. Neon PostgreSQL (DATABASE_URL에 sslmode=require 포함)."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from core.config import get_settings

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine, _SessionLocal
    if _engine is None:
        # Neon은 쉬는 동안 연결을 끊으므로 pre_ping으로 죽은 연결을 걸러낸다
        _engine = create_engine(get_settings().database_url, pool_pre_ping=True, pool_recycle=300)
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_session() -> Iterator[Session]:
    """FastAPI 의존성: 요청마다 세션 1개."""
    get_engine()
    assert _SessionLocal is not None
    with _SessionLocal() as session:
        yield session

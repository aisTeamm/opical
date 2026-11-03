"""DB 엔진/세션 (PRD D5).

- 로컬: postgresql+psycopg (docker compose)
- 배포: postgresql+auroradataapi (RDS Data API, Lambda는 VPC 밖)
  `uv sync --extra aws` 필요. 커넥션 풀이 의미 없으므로 NullPool.
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from core.config import get_settings

_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def get_engine() -> Engine:
    global _engine, _SessionLocal
    if _engine is None:
        s = get_settings()
        if s.database_url.startswith("postgresql+auroradataapi"):
            _engine = create_engine(
                s.database_url,
                poolclass=NullPool,
                connect_args={
                    "aurora_cluster_arn": s.aurora_cluster_arn,
                    "secret_arn": s.aurora_secret_arn,
                },
            )
        else:
            _engine = create_engine(s.database_url, poolclass=NullPool, pool_pre_ping=True)
        _SessionLocal = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def get_session() -> Iterator[Session]:
    """FastAPI 의존성: 요청마다 세션 1개."""
    get_engine()
    assert _SessionLocal is not None
    with _SessionLocal() as session:
        yield session

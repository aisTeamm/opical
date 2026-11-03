"""SQLAlchemy 모델 (docs/SCHEMA.md 테이블과 1:1).

테이블은 기능 PR에서 하나씩 추가한다. 예: core/models/user.py → 여기서 import 해야
Alembic autogenerate가 인식한다.
"""

from core.models.base import Base

__all__ = ["Base"]

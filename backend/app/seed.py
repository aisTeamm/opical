"""문항·표현 시드. 같은 id면 덮어쓰므로 CSV를 고칠 때마다 다시 돌려도 된다.
사용: uv run python -m app.seed"""

import csv
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

from core.db import get_engine
from core.models import Expression, Question

SEED_DIR = Path(__file__).resolve().parent.parent / "seed"


def load_questions() -> list[dict]:
    with (SEED_DIR / "questions.csv").open(encoding="utf-8") as f:
        return [
            {
                "id": r["id"],
                "type": r["type"],
                "topic": r["topic"],
                "difficulty": int(r["difficulty"]),
                "text": r["text"],
                "set_id": r["set_id"] or None,
                "set_order": int(r["set_order"]) if r["set_order"] else None,
                "audio_file": r["audio_file"] or None,
                "active": r["active"] == "1",
            }
            for r in csv.DictReader(f)
        ]


def load_expressions() -> list[dict]:
    with (SEED_DIR / "expressions.csv").open(encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def upsert(conn, model, rows: list[dict]) -> None:  # noqa: ANN001
    stmt = insert(model).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[model.id],
        set_={c: stmt.excluded[c] for c in rows[0] if c != "id"},
    )
    conn.execute(stmt)
    print(f"{model.__tablename__}: {len(rows)}개 넣음")


def main() -> None:
    with get_engine().begin() as conn:
        upsert(conn, Question, load_questions())
        upsert(conn, Expression, load_expressions())


if __name__ == "__main__":
    main()

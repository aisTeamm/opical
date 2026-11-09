"""알 → 판 나누기. 판·선반은 저장하지 않고 알로 계산한다.
홈 다이얼과 MY 내 공간이 같은 규칙을 쓴다."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from core.models import Egg

CARTON_SIZE = 30


def split_cartons(eggs: list[Egg], today: date) -> tuple[list[list[Egg]], list[Egg]]:
    """(선반에 올라간 다 찬 판들, 지금 채우는 판). eggs는 날짜 순.
    오늘 놓인 알로 판이 다 찼으면 그날은 꽉 찬 판을 지금 판으로 보여 주고,
    다음 날 선반으로 올린다."""
    full = len(eggs) // CARTON_SIZE
    if full and len(eggs) % CARTON_SIZE == 0 and eggs[-1].local_date == today:
        full -= 1
    shelf = [eggs[i * CARTON_SIZE : (i + 1) * CARTON_SIZE] for i in range(full)]
    return shelf, eggs[full * CARTON_SIZE :]


def user_eggs(db: Session, user_id: int) -> list[Egg]:
    return list(db.scalars(select(Egg).where(Egg.user_id == user_id).order_by(Egg.local_date)))

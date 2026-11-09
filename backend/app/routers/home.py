from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter

from app.deps import DB, CurrentUser
from app.services.eggs import CARTON_SIZE, split_cartons, user_eggs
from core.models import User
from core.schemas.home import CartonOut, EggOut, HomeOut, ShelfCarton

router = APIRouter(tags=["home"])


def _today(user: User) -> date:
    return datetime.now(ZoneInfo(user.timezone)).date()


@router.get("/home", response_model=HomeOut)
def home(user: CurrentUser, db: DB) -> HomeOut:
    today = _today(user)
    eggs = user_eggs(db, user.id)
    egg = eggs[-1] if eggs and eggs[-1].local_date == today else None
    egg_new = egg is not None and not egg.shown
    if egg_new:
        egg.shown = True  # 연출은 한 번만
        db.commit()
    _, current = split_cartons(eggs, today)
    return HomeOut(
        egg_today=egg is not None,
        egg_new=egg_new,
        carton_count=len(current),
        carton_full=len(current) == CARTON_SIZE,
    )


@router.get("/me/carton", response_model=CartonOut)
def carton(user: CurrentUser, db: DB) -> CartonOut:
    shelf, current = split_cartons(user_eggs(db, user.id), _today(user))
    return CartonOut(
        eggs=[EggOut(date=e.local_date, stamp_level=e.stamp_level) for e in current],
        shelf=[ShelfCarton(first=c[0].local_date, last=c[-1].local_date) for c in shelf],
    )

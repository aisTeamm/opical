from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import func, select

from app.deps import DB, CurrentUser
from core.models import Egg
from core.schemas.home import HomeOut

router = APIRouter(tags=["home"])

CARTON_SIZE = 30


@router.get("/home", response_model=HomeOut)
def home(user: CurrentUser, db: DB) -> HomeOut:
    today = datetime.now(ZoneInfo(user.timezone)).date()
    total = db.scalar(select(func.count()).select_from(Egg).where(Egg.user_id == user.id)) or 0
    egg = db.get(Egg, (user.id, today))
    egg_new = egg is not None and not egg.shown
    if egg_new:
        egg.shown = True  # 연출은 한 번만
        db.commit()
    # 판이 다 찬 날은 꽉 찬 다이얼을 보여 주고, 다음 날 빈 판으로 돌아간다
    carton_full = egg is not None and total % CARTON_SIZE == 0
    return HomeOut(
        egg_today=egg is not None,
        egg_new=egg_new,
        carton_count=CARTON_SIZE if carton_full else total % CARTON_SIZE,
        carton_full=carton_full,
    )

from datetime import date

from app.services.eggs import split_cartons
from core.models import Egg

TODAY = date(2026, 11, 9)
YESTERDAY = date(2026, 11, 8)


def eggs(n: int, last: date) -> list[Egg]:
    return [Egg(local_date=date(2026, 1, 1)) for _ in range(n - 1)] + [Egg(local_date=last)]


def test_full_cartons_go_to_shelf() -> None:
    shelf, current = split_cartons(eggs(77, YESTERDAY), TODAY)
    assert [len(c) for c in shelf] == [30, 30]
    assert len(current) == 17


def test_carton_filled_today_stays_until_tomorrow() -> None:
    shelf, current = split_cartons(eggs(60, TODAY), TODAY)
    assert len(shelf) == 1 and len(current) == 30
    shelf, current = split_cartons(eggs(60, YESTERDAY), TODAY)
    assert len(shelf) == 2 and current == []

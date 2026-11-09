from datetime import date

from app.routers.studies import week_of


def test_week_starts_monday() -> None:
    assert week_of(date(2026, 11, 9)) == date(2026, 11, 9)  # 월요일
    assert week_of(date(2026, 11, 11)) == date(2026, 11, 9)  # 수요일
    assert week_of(date(2026, 11, 15)) == date(2026, 11, 9)  # 일요일

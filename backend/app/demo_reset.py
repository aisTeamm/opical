"""시연 전 초기화. 시연 계정의 기록·알을 지우고, 지난 날짜의 알을 다시 넣는다.
사용: uv run python -m app.demo_reset            (사용자가 한 명이면 그 사람)
     uv run python -m app.demo_reset --user-id 1

결과: 이름 '픽알', 온보딩 전 상태, 선반에 다 찬 판 2개, 지금 판에 알 17개(도장 3개), 오늘은 빈 둥지.
시연에서 한 문항을 끝내면 홈 다이얼이 17칸 → 18칸이 된다."""

import argparse
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.services.storage import delete_recording
from core.db import get_engine
from core.models import Attempt, Egg, Exam, Profile, User

DEMO_NAME = "픽알"
SHELF_EGGS = 60  # 다 찬 판 2개
CURRENT_EGGS = 17
# 지금 판에서 모의고사를 본 날 (판 안 순서 → 예상 수준)
STAMPS = {6: "IM1", 15: "IM2", 16: "IM3"}


def past_practice_days(today: date, n: int) -> list[date]:
    """어제부터 거꾸로, 사흘에 하루는 쉬면서 n일. 오래된 날부터 돌려준다."""
    days: list[date] = []
    d = today - timedelta(days=1)
    while len(days) < n:
        if (today - d).days % 3 != 0:
            days.append(d)
        d -= timedelta(days=1)
    return days[::-1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", type=int)
    args = parser.parse_args()

    with Session(get_engine()) as db:
        if args.user_id:
            user = db.get(User, args.user_id)
        else:
            users = db.scalars(select(User)).all()
            if len(users) != 1:
                raise SystemExit(f"사용자가 {len(users)}명이에요. --user-id로 골라 주세요")
            user = users[0]
        if user is None:
            raise SystemExit("그 id의 사용자가 없어요")

        attempts = db.scalars(select(Attempt).where(Attempt.user_id == user.id)).all()
        for a in attempts:
            delete_recording(a.s3_key)
        db.execute(delete(Attempt).where(Attempt.user_id == user.id))
        db.execute(delete(Egg).where(Egg.user_id == user.id))
        db.execute(delete(Profile).where(Profile.user_id == user.id))  # 로그인하면 온보딩부터
        db.execute(delete(Exam).where(Exam.user_id == user.id))

        today = datetime.now(ZoneInfo(user.timezone)).date()
        days = past_practice_days(today, SHELF_EGGS + CURRENT_EGGS)
        for i, d in enumerate(days):
            stamp = STAMPS.get(i - SHELF_EGGS)
            db.add(Egg(user_id=user.id, local_date=d, stamp_level=stamp, shown=True))
        user.name = DEMO_NAME
        db.commit()
        print(f"user {user.id}: 기록 {len(attempts)}개 지움, 알 {len(days)}개 넣음")
        print(f"알 날짜: {days[0]} ~ {days[-1]}, 오늘({today})은 빈 둥지")


if __name__ == "__main__":
    main()

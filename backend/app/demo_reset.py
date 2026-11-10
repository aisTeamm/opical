"""시연 전 초기화. 시연 계정의 기록·알을 지우고, 지난 날짜의 알을 다시 넣는다.
사용: uv run python -m app.demo_reset            (사용자가 한 명이면 그 사람)
     uv run python -m app.demo_reset --user-id 1

결과: 이름 '픽알', 온보딩 전 상태, 선반에 다 찬 판 2개, 지금 판에 알 17개(도장 3개), 오늘은 빈 둥지.
스터디: 가짜 멤버 5명(provider=demo, 로그인 불가)과 이번 주 알,
IH 정복반(픽알 참여) + 모집 중 3개.
시연에서 한 문항을 끝내면 홈 다이얼이 17칸 → 18칸이 된다."""

import argparse
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.services.storage import delete_recording
from core.db import get_engine
from core.models import Attempt, Egg, Exam, Profile, Study, StudyCheer, StudyMember, User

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


# 가짜 멤버: (이름, 이번 주 알 개수, 오늘 놓았는지). 이번 주가 짧으면 놓을 수 있는 날만큼만
DEMO_MEMBERS = [
    ("기정", 3, True),
    ("수민", 5, False),
    ("현우", 1, False),
    ("지원", 2, True),
    ("하늘", 4, False),
]
# IH 정복반의 오늘 응원 (보낸 사람 → 받은 사람)
DEMO_CHEERS = [("기정", "픽알"), ("지원", "픽알"), ("수민", "기정")]
# (이름, 만든 사람, 목표, 시험일, 인원, 주간 목표, 멤버). "픽알"은 시연 계정
DEMO_STUDIES = [
    (
        "IH 정복반",
        "기정",
        "IH",
        date(2026, 11, 28),
        6,
        4,
        ["기정", "수민", "현우", "지원", "하늘", "픽알"],
    ),
    ("AL 도전 직장인반", "수민", "AL", date(2026, 12, 19), 6, 3, ["수민", "현우", "지원", "하늘"]),
    ("IM2 첫 시험반", "현우", "IM2", date(2026, 11, 28), 5, 5, ["현우", "지원"]),
    ("새벽 6시 오픽", "하늘", "IH", None, 8, 4, ["기정", "수민", "현우", "지원", "하늘"]),
]


def seed_studies(db: Session, user: User, today: date) -> None:
    people = {DEMO_NAME: user}
    for name, *_ in DEMO_MEMBERS:
        u = db.scalar(select(User).where(User.provider == "demo", User.provider_id == name))
        people[name] = u or User(provider="demo", provider_id=name, name=name)
        db.add(people[name])
    db.flush()
    ids = [u.id for u in people.values()]
    db.execute(delete(StudyMember).where(StudyMember.user_id.in_(ids)))
    db.execute(delete(Study).where(Study.owner_id.in_(ids)))

    monday = today - timedelta(days=today.weekday())
    week = [monday + timedelta(days=i) for i in range((today - monday).days + 1)]
    for name, n, on_today in DEMO_MEMBERS:
        uid = people[name].id
        db.execute(delete(Egg).where(Egg.user_id == uid))
        days = week if on_today else week[:-1]
        for d in days[-n:] if n else []:
            db.add(Egg(user_id=uid, local_date=d, shown=True))

    for name, owner, level, exam, cap, goal, members in DEMO_STUDIES:
        s = Study(owner_id=people[owner].id, name=name, target_level=level, exam_date=exam,
                  capacity=cap, weekly_goal=goal)  # fmt: skip
        db.add(s)
        db.flush()
        db.add_all(StudyMember(study_id=s.id, user_id=people[m].id) for m in members)
        if name == "IH 정복반":
            # 픽알이 오늘 연습해서 인증되면 보이는 응원. 기정·지원은 오늘 알이 있다
            for frm, to in DEMO_CHEERS:
                db.add(StudyCheer(study_id=s.id, from_user_id=people[frm].id,
                                  to_user_id=people[to].id, local_date=today))  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", type=int)
    args = parser.parse_args()

    with Session(get_engine()) as db:
        if args.user_id:
            user = db.get(User, args.user_id)
        else:
            users = db.scalars(select(User).where(User.provider == "kakao")).all()
            if len(users) != 1:
                raise SystemExit(f"카카오 사용자가 {len(users)}명이에요. --user-id로 골라 주세요")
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
        seed_studies(db, user, today)
        db.commit()
        print(f"user {user.id}: 기록 {len(attempts)}개 지움, 알 {len(days)}개 넣음")
        print(f"알 날짜: {days[0]} ~ {days[-1]}, 오늘({today})은 빈 둥지")


if __name__ == "__main__":
    main()

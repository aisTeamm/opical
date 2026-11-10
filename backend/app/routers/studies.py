"""스터디: 목록·만들기·참여·상세(멤버별 이번 주 알, 주간 목표 달성).
녹음 답변은 스터디에 공유하지 않는다 (모르는 사람끼리 목소리를 듣는 부담, 개인정보)."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.deps import DB, CurrentUser
from app.errors import AppError
from core.models import Egg, Study, StudyCheer, StudyMember, User
from core.schemas.study import CheerIn, MemberWeek, StudyIn, StudyList, StudyOut

router = APIRouter(prefix="/studies", tags=["studies"])


def week_of(today: date) -> date:
    """이번 주 월요일"""
    return today - timedelta(days=today.weekday())


def member_weeks(db: Session, study_id: int, me: int, today: date) -> list[MemberWeek]:
    """멤버마다 월요일~오늘 알 개수. 알이 많은 순, 같으면 들어온 순"""
    rows = db.execute(
        select(User.id, User.name, StudyMember.created_at)
        .join(StudyMember, StudyMember.user_id == User.id)
        .where(StudyMember.study_id == study_id)
    ).all()
    ids = [r.id for r in rows]
    eggs = db.execute(
        select(Egg.user_id, Egg.local_date).where(
            Egg.user_id.in_(ids), Egg.local_date >= week_of(today), Egg.local_date <= today
        )
    ).all()
    count = {i: 0 for i in ids}
    today_ids = set()
    for uid, d in eggs:
        count[uid] += 1
        if d == today:
            today_ids.add(uid)
    name = {r.id: r.name for r in rows}
    cheers: dict[int, list[int]] = {}
    for c in db.scalars(
        select(StudyCheer)
        .where(StudyCheer.study_id == study_id, StudyCheer.local_date == today)
        .order_by(StudyCheer.created_at)
    ):
        cheers.setdefault(c.to_user_id, []).append(c.from_user_id)
    members = [
        MemberWeek(
            user_id=r.id,
            name=r.name,
            eggs_this_week=count[r.id],
            today=r.id in today_ids,
            is_me=r.id == me,
            # 응원은 오늘 인증한 멤버에게만 보인다 (탈퇴한 멤버의 응원은 이름 없이 빠진다)
            cheered_by=[name[u] for u in cheers.get(r.id, []) if u in name]
            if r.id in today_ids
            else [],
            cheered_by_me=me in cheers.get(r.id, []),
        )
        for r in sorted(rows, key=lambda r: r.created_at)
    ]
    return sorted(members, key=lambda m: -m.eggs_this_week)


def to_out(db: Session, s: Study, me: int, today: date, with_members: bool) -> StudyOut:
    member_count = db.scalar(
        select(func.count()).select_from(StudyMember).where(StudyMember.study_id == s.id)
    )
    is_member = db.get(StudyMember, (s.id, me)) is not None
    return StudyOut(
        id=s.id,
        name=s.name,
        target_level=s.target_level,
        exam_date=s.exam_date,
        capacity=s.capacity,
        weekly_goal=s.weekly_goal,
        member_count=member_count or 0,
        is_member=is_member,
        members=member_weeks(db, s.id, me, today) if with_members else [],
    )


def _today(user: User) -> date:
    return datetime.now(ZoneInfo(user.timezone)).date()


@router.get("", response_model=StudyList)
def list_studies(user: CurrentUser, db: DB) -> StudyList:
    today = _today(user)
    my_ids = set(db.scalars(select(StudyMember.study_id).where(StudyMember.user_id == user.id)))
    mine, open_ = [], []
    for s in db.scalars(select(Study).order_by(Study.created_at.desc())):
        if s.id in my_ids:
            mine.append(to_out(db, s, user.id, today, with_members=True))
        elif (out := to_out(db, s, user.id, today, with_members=False)).member_count < s.capacity:
            open_.append(out)
    return StudyList(mine=mine, open=open_)


@router.post("", response_model=StudyOut, status_code=201)
def create_study(body: StudyIn, user: CurrentUser, db: DB) -> StudyOut:
    s = Study(owner_id=user.id, **body.model_dump())
    db.add(s)
    db.flush()
    db.add(StudyMember(study_id=s.id, user_id=user.id))  # 만든 사람은 바로 멤버
    db.commit()
    return to_out(db, s, user.id, _today(user), with_members=True)


@router.post("/{study_id}/join", response_model=StudyOut)
def join_study(study_id: int, user: CurrentUser, db: DB) -> StudyOut:
    s = db.get(Study, study_id)
    if s is None:
        raise AppError(404, "NOT_FOUND", "스터디를 찾을 수 없어요")
    if db.get(StudyMember, (s.id, user.id)) is None:
        n = db.scalar(
            select(func.count()).select_from(StudyMember).where(StudyMember.study_id == s.id)
        )
        if (n or 0) >= s.capacity:
            raise AppError(409, "STUDY_FULL", "자리가 다 찼어요")
        db.add(StudyMember(study_id=s.id, user_id=user.id))
        db.commit()
    return to_out(db, s, user.id, _today(user), with_members=True)


@router.get("/{study_id}", response_model=StudyOut)
def get_study(study_id: int, user: CurrentUser, db: DB) -> StudyOut:
    s = db.get(Study, study_id)
    if s is None:
        raise AppError(404, "NOT_FOUND", "스터디를 찾을 수 없어요")
    return to_out(db, s, user.id, _today(user), with_members=True)


def _require_member(db: Session, study_id: int, user_id: int) -> Study:
    s = db.get(Study, study_id)
    if s is None or db.get(StudyMember, (study_id, user_id)) is None:
        raise AppError(404, "NOT_FOUND", "스터디를 찾을 수 없어요")
    return s


@router.post("/{study_id}/cheers", response_model=StudyOut)
def cheer(study_id: int, body: CheerIn, user: CurrentUser, db: DB) -> StudyOut:
    """오늘 알을 놓은 다른 멤버에게 응원 👏 (하루 한 번, 이미 했으면 그대로)"""
    s = _require_member(db, study_id, user.id)
    today = _today(user)
    if body.to_user_id == user.id:
        raise AppError(400, "CHEER_SELF", "나에게는 응원할 수 없어요")
    if db.get(StudyMember, (study_id, body.to_user_id)) is None:
        raise AppError(404, "NOT_FOUND", "스터디 멤버가 아니에요")
    if db.get(Egg, (body.to_user_id, today)) is None:
        raise AppError(409, "NOT_CERTIFIED", "오늘 알을 놓은 멤버에게 응원할 수 있어요")
    key = (study_id, user.id, body.to_user_id, today)
    if db.get(StudyCheer, key) is None:
        db.add(
            StudyCheer(
                study_id=study_id,
                from_user_id=user.id,
                to_user_id=body.to_user_id,
                local_date=today,
            )
        )
        db.commit()
    return to_out(db, s, user.id, today, with_members=True)


@router.delete("/{study_id}/cheers/{to_user_id}", response_model=StudyOut)
def cancel_cheer(study_id: int, to_user_id: int, user: CurrentUser, db: DB) -> StudyOut:
    s = _require_member(db, study_id, user.id)
    today = _today(user)
    c = db.get(StudyCheer, (study_id, user.id, to_user_id, today))
    if c:
        db.delete(c)
        db.commit()
    return to_out(db, s, user.id, today, with_members=True)

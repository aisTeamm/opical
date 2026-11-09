from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.deps import DB, CurrentUser
from app.errors import AppError
from app.services.exams import upcoming, user_exams
from core.models import Exam, Profile, User
from core.schemas.auth import UserMe
from core.schemas.profile import ProfileIn, ProfileOut

router = APIRouter(tags=["me"])


def to_user_me(db: Session, user: User) -> UserMe:
    return UserMe(id=user.id, name=user.name, onboarded=db.get(Profile, user.id) is not None)


@router.get("/me", response_model=UserMe)
def get_me(user: CurrentUser, db: DB) -> UserMe:
    return to_user_me(db, user)


@router.get("/me/profile", response_model=ProfileOut)
def get_profile(user: CurrentUser, db: DB) -> ProfileOut:
    p = db.get(Profile, user.id)
    if p is None:
        raise AppError(404, "NOT_FOUND", "온보딩을 먼저 마쳐 주세요")
    return _profile_out(db, user, p)


@router.put("/me/profile", response_model=ProfileOut)
def put_profile(body: ProfileIn, user: CurrentUser, db: DB) -> ProfileOut:
    """온보딩을 마칠 때, 그리고 나중에 내 정보를 고칠 때."""
    p = db.get(Profile, user.id) or Profile(user_id=user.id)
    p.target_level = body.target_level
    p.survey_topics = list(dict.fromkeys(body.survey_topics))  # 중복 제거, 순서 유지
    p.self_level = body.self_level
    db.add(p)
    # 시험일은 exams에: 다가오는 시험이 있으면 고치고, 없으면 새로 등록 (비우면 그대로 둔다)
    if body.exam_date:
        nxt = upcoming(user_exams(db, user.id), _today(user))
        if nxt:
            nxt.exam_date, nxt.target_level = body.exam_date, body.target_level
        else:
            db.add(Exam(user_id=user.id, exam_date=body.exam_date, target_level=body.target_level))
    db.commit()
    return _profile_out(db, user, p)


def _today(user: User) -> date:
    return datetime.now(ZoneInfo(user.timezone)).date()


def _profile_out(db: Session, user: User, p: Profile) -> ProfileOut:
    nxt = upcoming(user_exams(db, user.id), _today(user))
    return ProfileOut(
        target_level=p.target_level,
        exam_date=nxt.exam_date if nxt else None,
        survey_topics=p.survey_topics,
        self_level=p.self_level,
    )

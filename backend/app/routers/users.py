from fastapi import APIRouter
from sqlalchemy.orm import Session

from app.deps import DB, CurrentUser
from app.errors import AppError
from core.models import Profile, User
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
    return ProfileOut.model_validate(p, from_attributes=True)


@router.put("/me/profile", response_model=ProfileOut)
def put_profile(body: ProfileIn, user: CurrentUser, db: DB) -> ProfileOut:
    """온보딩을 마칠 때, 그리고 나중에 내 정보를 고칠 때."""
    p = db.get(Profile, user.id) or Profile(user_id=user.id)
    p.target_level = body.target_level
    p.exam_date = body.exam_date
    p.survey_topics = list(dict.fromkeys(body.survey_topics))  # 중복 제거, 순서 유지
    p.self_level = body.self_level
    db.add(p)
    db.commit()
    return ProfileOut.model_validate(p, from_attributes=True)

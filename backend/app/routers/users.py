from fastapi import APIRouter

from app.deps import CurrentUser
from core.schemas.auth import UserMe

router = APIRouter(tags=["me"])


@router.get("/me", response_model=UserMe)
def get_me(user: CurrentUser) -> UserMe:
    return UserMe(id=user.id, name=user.name)

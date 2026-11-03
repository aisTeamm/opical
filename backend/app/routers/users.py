"""docs/API.md §1 — /users/me."""

from fastapi import APIRouter

from app.errors import not_implemented
from core.schemas.auth import UserMe, UserUpdateRequest

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserMe)
def get_me() -> UserMe:
    raise not_implemented("GET /users/me")


@router.patch("/me", response_model=UserMe)
def update_me(body: UserUpdateRequest) -> UserMe:
    raise not_implemented("PATCH /users/me")

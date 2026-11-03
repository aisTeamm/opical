"""docs/API.md §1 — 계약만 공개된 상태. 구현: feature/be-*-auth (9주 차)."""

from fastapi import APIRouter, Response

from app.errors import not_implemented
from core.schemas.auth import AuthResponse, LoginRequest, SignupRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse, status_code=201)
def signup(body: SignupRequest) -> AuthResponse:
    raise not_implemented("POST /auth/signup")


@router.post("/login", response_model=AuthResponse)
def login(body: LoginRequest) -> AuthResponse:
    raise not_implemented("POST /auth/login")


@router.post("/refresh", response_model=TokenResponse)
def refresh() -> TokenResponse:
    raise not_implemented("POST /auth/refresh")


@router.post("/logout", status_code=204, response_class=Response)
def logout() -> Response:
    raise not_implemented("POST /auth/logout")

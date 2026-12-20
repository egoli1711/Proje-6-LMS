"""Authentication API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.dependencies import (
    enforce_login_rate_limit,
    get_current_token_payload,
    get_current_user,
)
from backend.core.security import create_access_token, token_blacklist
from backend.schemas.auth import AuthUserSummary, LogoutResponse, RegisterRequest, TokenResponse
from backend.services.auth_service import authenticate_user, register_user
from database import get_db
from models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=AuthUserSummary,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    return register_user(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Obtain JWT access token",
    dependencies=[Depends(enforce_login_rate_limit)],
)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    user = authenticate_user(db, email=form_data.username, password=form_data.password)
    token, _jti = create_access_token(subject=str(user.id), role=user.role)
    settings = get_settings()
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.get("/me", response_model=AuthUserSummary, summary="Get authenticated user")
def get_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/logout", response_model=LogoutResponse, summary="Revoke current access token")
def logout(payload: dict = Depends(get_current_token_payload)) -> LogoutResponse:
    jti = str(payload.get("jti", ""))
    if jti:
        token_blacklist.revoke(jti)
    return LogoutResponse(message="Successfully logged out.")

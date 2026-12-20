"""Reusable FastAPI authentication, authorization, and rate-limiting dependencies."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.exceptions import ForbiddenError, UnauthorizedError
from backend.core.security import decode_access_token, rate_limiter, token_blacklist
from database import get_db
from models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def get_current_token_payload(token: str | None = Depends(oauth2_scheme)) -> dict:
    """Extract, verify, and check revocation status of the Bearer JWT."""
    if not token:
        raise UnauthorizedError("Authentication token is required.", "MISSING_TOKEN")
    payload = decode_access_token(token)
    jti = str(payload.get("jti", ""))
    if token_blacklist.is_revoked(jti):
        raise UnauthorizedError("Token has been revoked. Please log in again.", "TOKEN_REVOKED")
    return payload


def get_current_user(
    payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Load the authenticated, active user from the database."""
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError) as exc:
        raise UnauthorizedError("Invalid token subject.", "INVALID_TOKEN") from exc

    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("User account not found.", "USER_NOT_FOUND")
    if not user.is_active:
        raise UnauthorizedError("User account is inactive.", "USER_INACTIVE")
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Return a dependency enforcing that the authenticated user holds an allowed role."""

    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise ForbiddenError(
                "You do not have permission to perform this action.",
                "INSUFFICIENT_ROLE",
            )
        return current_user

    return role_checker


def enforce_login_rate_limit(request: Request) -> None:
    """Apply sliding-window rate limiting to the login endpoint."""
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    client_host = request.client.host if request.client else "unknown"
    rate_limiter.check(
        key=f"login:{client_host}",
        limit=settings.login_rate_limit_max,
        window_seconds=settings.login_rate_limit_window_seconds,
    )


def enforce_ai_rate_limit(current_user: User = Depends(get_current_user)) -> User:
    """Apply per-user rate limiting to AI endpoints."""
    settings = get_settings()
    if settings.rate_limit_enabled:
        rate_limiter.check(
            key=f"ai:{current_user.id}",
            limit=settings.ai_rate_limit_max,
            window_seconds=settings.ai_rate_limit_window_seconds,
        )
    return current_user

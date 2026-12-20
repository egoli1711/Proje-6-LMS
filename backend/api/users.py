"""User profile and admin user management API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.user import UserAdminUpdate, UserProfileUpdate, UserResponse
from backend.services.auth_service import list_users, update_own_profile, update_user_admin
from database import get_db
from models import User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse, summary="Get current user profile")
def get_my_profile(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me", response_model=UserResponse, summary="Update current user profile")
def patch_my_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> User:
    return update_own_profile(db, current_user, payload)


@router.get(
    "",
    response_model=list[UserResponse],
    summary="List all users (admin only)",
)
def admin_list_users(
    role: str | None = Query(default=None),
    search: str | None = Query(default=None),
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> list[User]:
    return list_users(db, role=role, search=search)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user role or status (admin only)",
)
def admin_update_user(
    user_id: int,
    payload: UserAdminUpdate,
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> User:
    return update_user_admin(db, user_id, payload)

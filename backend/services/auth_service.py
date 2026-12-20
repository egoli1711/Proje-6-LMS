"""Business logic for authentication, registration, and user management."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from backend.core.security import hash_password, verify_password
from backend.schemas.auth import RegisterRequest
from backend.schemas.user import UserAdminUpdate, UserProfileUpdate
from models import User


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_user(db: Session, payload: RegisterRequest) -> User:
    """Register a new user. Always forces the 'student' role."""
    email = normalize_email(payload.email)
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise ConflictError("An account with this email already exists.", "EMAIL_ALREADY_EXISTS")

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        role="student",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Verify credentials and return the active user."""
    normalized = normalize_email(email)
    user = db.scalar(select(User).where(User.email == normalized))
    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.", "INVALID_CREDENTIALS")
    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated.", "USER_INACTIVE")
    return user


def update_own_profile(db: Session, user: User, payload: UserProfileUpdate) -> User:
    """Update the authenticated user's editable profile fields."""
    user.full_name = payload.full_name.strip()
    db.commit()
    db.refresh(user)
    return user


def list_users(db: Session, role: str | None = None, search: str | None = None) -> list[User]:
    """List users for admin management."""
    stmt = select(User).order_by(User.created_at.desc(), User.id.desc())
    if role:
        stmt = stmt.where(User.role == role)
    users = list(db.scalars(stmt).all())
    if search:
        q = search.strip().lower()
        users = [u for u in users if q in u.full_name.lower() or q in u.email.lower()]
    return users


def update_user_admin(db: Session, user_id: int, payload: UserAdminUpdate) -> User:
    """Allow admins to modify user roles and active status."""
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.", "USER_NOT_FOUND")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return user

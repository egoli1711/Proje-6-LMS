"""Analytics dashboard API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.analytics import (
    AdminAnalyticsResponse,
    InstructorAnalyticsResponse,
    StudentAnalyticsResponse,
)
from backend.services.analytics_service import (
    get_admin_analytics,
    get_instructor_analytics,
    get_student_analytics,
)
from database import get_db
from models import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/admin",
    response_model=AdminAnalyticsResponse,
    summary="System-wide analytics (admin only)",
)
def admin_analytics(
    _admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
) -> AdminAnalyticsResponse:
    return get_admin_analytics(db)


@router.get(
    "/instructor",
    response_model=InstructorAnalyticsResponse,
    summary="Instructor course and enrollment analytics",
)
def instructor_analytics(
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> InstructorAnalyticsResponse:
    return get_instructor_analytics(db, current_user)


@router.get(
    "/student",
    response_model=StudentAnalyticsResponse,
    summary="Student learning analytics",
)
def student_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StudentAnalyticsResponse:
    return get_student_analytics(db, current_user)

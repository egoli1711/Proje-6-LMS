"""Learning progress API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user
from backend.schemas.progress import (
    CourseProgressResponse,
    LessonCompleteResponse,
    MyProgressSummaryResponse,
)
from backend.services.progress_service import (
    complete_lesson,
    get_course_progress,
    get_my_progress,
)
from database import get_db
from models import User

router = APIRouter(prefix="/progress", tags=["Progress"])


@router.post(
    "/lessons/{lesson_id}/complete",
    response_model=LessonCompleteResponse,
    summary="Mark a lesson as completed",
)
def mark_lesson_complete(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LessonCompleteResponse:
    return complete_lesson(db, current_user, lesson_id)


@router.get(
    "/courses/{course_id}",
    response_model=CourseProgressResponse,
    summary="Get current user's progress in a course",
)
def read_course_progress(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CourseProgressResponse:
    return get_course_progress(db, current_user, course_id)


@router.get(
    "/me",
    response_model=MyProgressSummaryResponse,
    summary="Get overall learning progress summary",
)
def read_my_progress(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MyProgressSummaryResponse:
    return get_my_progress(db, current_user)

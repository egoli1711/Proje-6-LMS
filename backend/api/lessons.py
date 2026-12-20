"""Lesson API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.lesson import LessonCreate, LessonResponse, LessonUpdate
from backend.services.lesson_service import (
    create_lesson,
    delete_lesson,
    get_lesson,
    list_course_lessons,
    update_lesson,
)
from database import get_db
from models import Lesson, User

router = APIRouter(tags=["Lessons"])


@router.get(
    "/courses/{course_id}/lessons",
    response_model=list[LessonResponse],
    summary="List lessons for a course",
)
def get_lessons_for_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Lesson]:
    return list_course_lessons(db, course_id, current_user)


@router.post(
    "/courses/{course_id}/lessons",
    response_model=LessonResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a lesson to a course (owner/admin)",
)
def add_lesson_to_course(
    course_id: int,
    payload: LessonCreate,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> Lesson:
    return create_lesson(db, course_id, payload, current_user)


@router.get("/lessons/{lesson_id}", response_model=LessonResponse, summary="Get a lesson")
def read_lesson(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Lesson:
    return get_lesson(db, lesson_id, current_user)


@router.patch(
    "/lessons/{lesson_id}",
    response_model=LessonResponse,
    summary="Update a lesson (owner/admin)",
)
def patch_lesson(
    lesson_id: int,
    payload: LessonUpdate,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> Lesson:
    return update_lesson(db, lesson_id, payload, current_user)


@router.delete(
    "/lessons/{lesson_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a lesson (owner/admin)",
)
def remove_lesson(
    lesson_id: int,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> Response:
    delete_lesson(db, lesson_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

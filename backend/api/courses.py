"""Course API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.course import CourseCreate, CourseResponse, CourseUpdate
from backend.services.course_service import (
    archive_course,
    create_course,
    get_course_detail,
    get_my_courses,
    list_courses,
    update_course,
)
from database import get_db
from models import User

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get("", response_model=list[CourseResponse], summary="List accessible courses")
def list_all_courses(
    category: str | None = Query(default=None),
    level: str | None = Query(default=None),
    search: str | None = Query(default=None),
    course_status: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CourseResponse]:
    return list_courses(
        db,
        current_user,
        category=category,
        level=level,
        search=search,
        status=course_status,
    )


@router.get(
    "/my",
    response_model=list[CourseResponse],
    summary="List courses owned by the current instructor/admin",
)
def list_my_courses(
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> list[CourseResponse]:
    return get_my_courses(db, current_user)


@router.get("/{course_id}", response_model=CourseResponse, summary="Get course detail")
def get_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CourseResponse:
    return get_course_detail(db, course_id, current_user)


@router.post(
    "",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new course (instructor/admin)",
)
def create_new_course(
    payload: CourseCreate,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> CourseResponse:
    return create_course(db, payload, current_user)


@router.patch(
    "/{course_id}",
    response_model=CourseResponse,
    summary="Update a course (owner/admin)",
)
def patch_course(
    course_id: int,
    payload: CourseUpdate,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> CourseResponse:
    return update_course(db, course_id, payload, current_user)


@router.delete(
    "/{course_id}",
    response_model=CourseResponse,
    summary="Archive a course (owner/admin)",
)
def delete_course(
    course_id: int,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> CourseResponse:
    return archive_course(db, course_id, current_user)

"""Enrollment API routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.enrollment import (
    CourseEnrollmentStudentResponse,
    EnrollmentCreate,
    EnrollmentResponse,
    MyEnrollmentResponse,
)
from backend.services.enrollment_service import (
    enroll_user,
    get_course_enrollments,
    get_my_enrollments,
)
from database import get_db
from models import Enrollment, User

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.post(
    "",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enroll current user in a published course",
)
def create_enrollment(
    payload: EnrollmentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Enrollment:
    return enroll_user(db, current_user, payload.course_id)


@router.get(
    "/me",
    response_model=list[MyEnrollmentResponse],
    summary="List current user's enrollments",
)
def list_my_enrollments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MyEnrollmentResponse]:
    return get_my_enrollments(db, current_user)


@router.get(
    "/course/{course_id}",
    response_model=list[CourseEnrollmentStudentResponse],
    summary="List students enrolled in a course (owner/admin)",
)
def list_course_enrollments(
    course_id: int,
    current_user: User = Depends(require_roles("instructor", "admin")),
    db: Session = Depends(get_db),
) -> list[CourseEnrollmentStudentResponse]:
    return get_course_enrollments(db, course_id, current_user)

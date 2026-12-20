"""Business logic for student course enrollments with batched progress queries."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import BadRequestError, ConflictError
from backend.schemas.enrollment import (
    CourseEnrollmentStudentResponse,
    MyEnrollmentResponse,
)
from backend.services.course_service import ensure_course_owner_or_admin, get_course_or_404
from models import Course, Enrollment, LessonProgress, User


def enroll_user(db: Session, user: User, course_id: int) -> Enrollment:
    course = get_course_or_404(db, course_id)
    if course.status != "published":
        raise BadRequestError(
            "Enrollment is only allowed for published courses.",
            "COURSE_NOT_ENROLLABLE",
        )

    existing = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.id,
            Enrollment.course_id == course_id,
        )
    )
    if existing is not None:
        raise ConflictError("You are already enrolled in this course.", "ALREADY_ENROLLED")

    enrollment = Enrollment(user_id=user.id, course_id=course_id, status="active")
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def get_my_enrollments(db: Session, user: User) -> list[MyEnrollmentResponse]:
    """List current user's enrollments with batched lesson progress counts."""
    stmt = (
        select(Enrollment)
        .options(
            joinedload(Enrollment.course).joinedload(Course.instructor),
            joinedload(Enrollment.course).joinedload(Course.lessons),
        )
        .where(Enrollment.user_id == user.id)
        .order_by(Enrollment.enrolled_at.desc(), Enrollment.id.desc())
    )
    enrollments = list(db.scalars(stmt).unique().all())

    all_pub_ids = [
        lesson.id
        for enrollment in enrollments
        for lesson in enrollment.course.lessons
        if lesson.is_published
    ]
    completed_set: set[int] = set()
    if all_pub_ids:
        completed_set = set(
            db.scalars(
                select(LessonProgress.lesson_id).where(
                    LessonProgress.user_id == user.id,
                    LessonProgress.lesson_id.in_(all_pub_ids),
                    LessonProgress.is_completed.is_(True),
                )
            ).all()
        )

    results: list[MyEnrollmentResponse] = []
    for enrollment in enrollments:
        course = enrollment.course
        pub_ids = [lesson.id for lesson in course.lessons if lesson.is_published]
        total = len(pub_ids)
        completed = sum(1 for lid in pub_ids if lid in completed_set)
        percent = round((completed / total) * 100.0, 2) if total > 0 else 0.0
        results.append(
            MyEnrollmentResponse(
                id=enrollment.id,
                user_id=enrollment.user_id,
                course_id=course.id,
                course_title=course.title,
                course_category=course.category,
                course_level=course.level,
                course_status=course.status,
                instructor_name=course.instructor.full_name if course.instructor else "Unknown",
                thumbnail_url=course.thumbnail_url,
                enrolled_at=enrollment.enrolled_at,
                status=enrollment.status,
                total_lessons=total,
                completed_lessons=completed,
                progress_percent=percent,
            )
        )
    return results


def get_course_enrollments(
    db: Session,
    course_id: int,
    current_user: User,
) -> list[CourseEnrollmentStudentResponse]:
    """List students enrolled in a course with batched completion counts."""
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    stmt = (
        select(Enrollment)
        .options(joinedload(Enrollment.user))
        .where(Enrollment.course_id == course_id)
        .order_by(Enrollment.enrolled_at.desc(), Enrollment.id.desc())
    )
    enrollments = list(db.scalars(stmt).all())

    published_ids = [lesson.id for lesson in course.lessons if lesson.is_published]
    total = len(published_ids)
    completed_by_user: dict[int, int] = {}

    if total > 0 and enrollments:
        user_ids = [e.user_id for e in enrollments]
        rows = db.execute(
            select(LessonProgress.user_id, LessonProgress.lesson_id).where(
                LessonProgress.user_id.in_(user_ids),
                LessonProgress.lesson_id.in_(published_ids),
                LessonProgress.is_completed.is_(True),
            )
        ).all()
        for uid, _lid in rows:
            completed_by_user[uid] = completed_by_user.get(uid, 0) + 1

    results: list[CourseEnrollmentStudentResponse] = []
    for enrollment in enrollments:
        completed = completed_by_user.get(enrollment.user_id, 0)
        percent = round((completed / total) * 100.0, 2) if total > 0 else 0.0
        results.append(
            CourseEnrollmentStudentResponse(
                enrollment_id=enrollment.id,
                user_id=enrollment.user_id,
                full_name=enrollment.user.full_name,
                email=enrollment.user.email,
                enrolled_at=enrollment.enrolled_at,
                status=enrollment.status,
                completed_lessons=completed,
                total_lessons=total,
                progress_percent=percent,
            )
        )
    return results

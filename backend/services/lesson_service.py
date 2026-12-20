"""Business logic for course lessons and access control."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import ForbiddenError, NotFoundError
from backend.schemas.lesson import LessonCreate, LessonUpdate
from backend.services.course_service import ensure_course_owner_or_admin, get_course_or_404
from models import Enrollment, Lesson, User


def get_lesson_or_404(db: Session, lesson_id: int) -> Lesson:
    stmt = select(Lesson).options(joinedload(Lesson.course)).where(Lesson.id == lesson_id)
    lesson = db.scalars(stmt).first()
    if lesson is None:
        raise NotFoundError("Lesson not found.", "LESSON_NOT_FOUND")
    return lesson


def is_user_enrolled(db: Session, user_id: int, course_id: int) -> bool:
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user_id,
            Enrollment.course_id == course_id,
            Enrollment.status == "active",
        )
    )
    return enrollment is not None


def ensure_lesson_read_access(db: Session, lesson: Lesson, current_user: User) -> None:
    """Verify the user can read the specified lesson content."""
    course = lesson.course
    if current_user.role == "admin" or course.instructor_id == current_user.id:
        return
    if course.status != "published" or not lesson.is_published:
        raise ForbiddenError("This lesson is not currently available.", "LESSON_FORBIDDEN")
    if not is_user_enrolled(db, current_user.id, course.id):
        raise ForbiddenError(
            "You must be enrolled in this course to view its lessons.",
            "ENROLLMENT_REQUIRED",
        )


def list_course_lessons(db: Session, course_id: int, current_user: User) -> list[Lesson]:
    course = get_course_or_404(db, course_id)
    is_owner_or_admin = current_user.role == "admin" or course.instructor_id == current_user.id
    if course.status != "published" and not is_owner_or_admin:
        raise ForbiddenError("This course is not currently available.", "COURSE_NOT_PUBLISHED")

    stmt = (
        select(Lesson)
        .where(Lesson.course_id == course_id)
        .order_by(Lesson.position.asc(), Lesson.id.asc())
    )
    if not is_owner_or_admin:
        stmt = stmt.where(Lesson.is_published.is_(True))
    return list(db.scalars(stmt).all())


def create_lesson(
    db: Session,
    course_id: int,
    payload: LessonCreate,
    current_user: User,
) -> Lesson:
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    lesson = Lesson(
        course_id=course.id,
        title=payload.title.strip(),
        content=payload.content,
        video_url=payload.video_url.strip() if payload.video_url else None,
        document_url=payload.document_url.strip() if payload.document_url else None,
        position=payload.position,
        is_published=payload.is_published,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def get_lesson(db: Session, lesson_id: int, current_user: User) -> Lesson:
    lesson = get_lesson_or_404(db, lesson_id)
    ensure_lesson_read_access(db, lesson, current_user)
    return lesson


def update_lesson(
    db: Session,
    lesson_id: int,
    payload: LessonUpdate,
    current_user: User,
) -> Lesson:
    lesson = get_lesson_or_404(db, lesson_id)
    ensure_course_owner_or_admin(lesson.course, current_user)

    for field, value in payload.model_dump(exclude_unset=True).items():
        if field in ("title", "video_url", "document_url") and isinstance(value, str):
            value = value.strip()
        setattr(lesson, field, value)

    db.commit()
    db.refresh(lesson)
    return lesson


def delete_lesson(db: Session, lesson_id: int, current_user: User) -> None:
    lesson = get_lesson_or_404(db, lesson_id)
    ensure_course_owner_or_admin(lesson.course, current_user)
    db.delete(lesson)
    db.commit()

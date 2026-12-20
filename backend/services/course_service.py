"""Business logic for course management and visibility rules."""

from __future__ import annotations

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import ForbiddenError, NotFoundError
from backend.schemas.course import CourseCreate, CourseResponse, CourseUpdate
from models import Course, User


def serialize_course(course: Course, viewer: User) -> CourseResponse:
    """Convert a Course ORM object into a response schema with role-aware lesson counts."""
    is_owner_or_admin = viewer.role == "admin" or course.instructor_id == viewer.id
    if is_owner_or_admin:
        lesson_count = len(course.lessons)
    else:
        lesson_count = sum(1 for lesson in course.lessons if lesson.is_published)

    return CourseResponse(
        id=course.id,
        title=course.title,
        description=course.description,
        category=course.category,
        level=course.level,
        instructor_id=course.instructor_id,
        instructor_name=course.instructor.full_name if course.instructor else "Unknown",
        thumbnail_url=course.thumbnail_url,
        status=course.status,
        lesson_count=lesson_count,
        created_at=course.created_at,
        updated_at=course.updated_at,
    )


def ensure_course_owner_or_admin(course: Course, user: User) -> None:
    """Enforce that only the owning instructor or an admin can mutate a course."""
    if user.role == "admin":
        return
    if user.role == "instructor" and course.instructor_id == user.id:
        return
    raise ForbiddenError("You do not have permission to manage this course.", "COURSE_FORBIDDEN")


def get_course_or_404(db: Session, course_id: int) -> Course:
    stmt = (
        select(Course)
        .options(joinedload(Course.instructor), joinedload(Course.lessons))
        .where(Course.id == course_id)
    )
    course = db.scalars(stmt).unique().first()
    if course is None:
        raise NotFoundError("Course not found.", "COURSE_NOT_FOUND")
    return course


def list_courses(
    db: Session,
    current_user: User,
    *,
    category: str | None = None,
    level: str | None = None,
    search: str | None = None,
    status: str | None = None,
) -> list[CourseResponse]:
    stmt = select(Course).options(joinedload(Course.instructor), joinedload(Course.lessons))

    if current_user.role == "admin":
        if status:
            stmt = stmt.where(Course.status == status)
    elif current_user.role == "instructor":
        if status:
            if status == "published":
                stmt = stmt.where(Course.status == "published")
            else:
                stmt = stmt.where(Course.status == status, Course.instructor_id == current_user.id)
        else:
            stmt = stmt.where(
                or_(Course.status == "published", Course.instructor_id == current_user.id)
            )
    else:
        stmt = stmt.where(Course.status == "published")

    if category:
        stmt = stmt.where(Course.category == category)
    if level:
        stmt = stmt.where(Course.level == level)

    stmt = stmt.order_by(Course.created_at.desc(), Course.id.desc())
    courses = list(db.scalars(stmt).unique().all())

    if search:
        q = search.strip().lower()
        courses = [
            c
            for c in courses
            if q in c.title.lower() or q in c.description.lower() or q in c.category.lower()
        ]

    return [serialize_course(c, current_user) for c in courses]


def get_course_detail(db: Session, course_id: int, current_user: User) -> CourseResponse:
    course = get_course_or_404(db, course_id)
    is_owner_or_admin = current_user.role == "admin" or course.instructor_id == current_user.id
    if course.status != "published" and not is_owner_or_admin:
        raise ForbiddenError("This course is not currently available.", "COURSE_NOT_PUBLISHED")
    return serialize_course(course, current_user)


def get_my_courses(db: Session, current_user: User) -> list[CourseResponse]:
    stmt = (
        select(Course)
        .options(joinedload(Course.instructor), joinedload(Course.lessons))
        .where(Course.instructor_id == current_user.id)
        .order_by(Course.created_at.desc(), Course.id.desc())
    )
    courses = list(db.scalars(stmt).unique().all())
    return [serialize_course(c, current_user) for c in courses]


def create_course(db: Session, payload: CourseCreate, current_user: User) -> CourseResponse:
    course = Course(
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.strip(),
        level=payload.level,
        instructor_id=current_user.id,
        thumbnail_url=payload.thumbnail_url.strip() if payload.thumbnail_url else None,
        status=payload.status,
    )
    db.add(course)
    db.commit()
    return serialize_course(get_course_or_404(db, course.id), current_user)


def update_course(
    db: Session,
    course_id: int,
    payload: CourseUpdate,
    current_user: User,
) -> CourseResponse:
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    for field, value in payload.model_dump(exclude_unset=True).items():
        if isinstance(value, str):
            value = value.strip()
        setattr(course, field, value)

    db.commit()
    return serialize_course(get_course_or_404(db, course.id), current_user)


def archive_course(db: Session, course_id: int, current_user: User) -> CourseResponse:
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)
    course.status = "archived"
    db.commit()
    return serialize_course(get_course_or_404(db, course.id), current_user)

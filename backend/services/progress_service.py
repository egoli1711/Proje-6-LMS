"""Business logic for tracking lesson completion and calculating course progress."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import ForbiddenError
from backend.schemas.progress import (
    CourseProgressResponse,
    LessonCompleteResponse,
    MyProgressSummaryResponse,
    RecentCompletedLesson,
)
from backend.services.course_service import get_course_or_404
from backend.services.lesson_service import (
    ensure_lesson_read_access,
    get_lesson_or_404,
    is_user_enrolled,
)
from models import Course, Enrollment, Lesson, LessonProgress, User, utcnow


def get_course_progress(db: Session, user: User, course_id: int) -> CourseProgressResponse:
    course = get_course_or_404(db, course_id)
    is_owner_or_admin = user.role == "admin" or course.instructor_id == user.id
    if not is_owner_or_admin and not is_user_enrolled(db, user.id, course.id):
        raise ForbiddenError(
            "You must be enrolled in this course to view progress.",
            "ENROLLMENT_REQUIRED",
        )

    published_lesson_ids = [lesson.id for lesson in course.lessons if lesson.is_published]
    total_lessons = len(published_lesson_ids)
    if total_lessons == 0:
        return CourseProgressResponse(
            course_id=course.id,
            course_title=course.title,
            completed_lessons=0,
            total_lessons=0,
            progress_percent=0.0,
            completed_lesson_ids=[],
        )

    completed_ids = list(
        db.scalars(
            select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == user.id,
                LessonProgress.lesson_id.in_(published_lesson_ids),
                LessonProgress.is_completed.is_(True),
            )
        ).all()
    )
    completed_count = len(completed_ids)
    percent = round((completed_count / total_lessons) * 100.0, 2)
    return CourseProgressResponse(
        course_id=course.id,
        course_title=course.title,
        completed_lessons=completed_count,
        total_lessons=total_lessons,
        progress_percent=percent,
        completed_lesson_ids=completed_ids,
    )


def complete_lesson(db: Session, user: User, lesson_id: int) -> LessonCompleteResponse:
    lesson = get_lesson_or_404(db, lesson_id)
    ensure_lesson_read_access(db, lesson, user)

    now = utcnow()
    record = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    )
    if record is None:
        record = LessonProgress(
            user_id=user.id,
            lesson_id=lesson.id,
            is_completed=True,
            completed_at=now,
        )
        db.add(record)
    else:
        record.is_completed = True
        if record.completed_at is None:
            record.completed_at = now

    db.commit()
    db.refresh(record)

    course = get_course_or_404(db, lesson.course_id)
    published_ids = [item.id for item in course.lessons if item.is_published]
    total = len(published_ids)
    completed_count = 0
    if total > 0:
        completed_count = len(
            list(
                db.scalars(
                    select(LessonProgress.lesson_id).where(
                        LessonProgress.user_id == user.id,
                        LessonProgress.lesson_id.in_(published_ids),
                        LessonProgress.is_completed.is_(True),
                    )
                ).all()
            )
        )
    percent = round((completed_count / total) * 100.0, 2) if total > 0 else 0.0

    return LessonCompleteResponse(
        lesson_id=lesson.id,
        course_id=lesson.course_id,
        is_completed=record.is_completed,
        completed_at=record.completed_at or now,
        course_progress_percent=percent,
        completed_lessons=completed_count,
        total_lessons=total,
    )


def get_my_progress(db: Session, user: User) -> MyProgressSummaryResponse:
    """Compute progress across all enrolled courses in batched SQL (no N+1 loop)."""
    stmt = (
        select(Enrollment)
        .options(joinedload(Enrollment.course).joinedload(Course.lessons))
        .where(Enrollment.user_id == user.id)
        .order_by(Enrollment.enrolled_at.desc())
    )
    enrollments = list(db.scalars(stmt).unique().all())

    all_published_ids = [
        lesson.id
        for enrollment in enrollments
        for lesson in enrollment.course.lessons
        if lesson.is_published
    ]

    completed_set: set[int] = set()
    if all_published_ids:
        completed_set = set(
            db.scalars(
                select(LessonProgress.lesson_id).where(
                    LessonProgress.user_id == user.id,
                    LessonProgress.lesson_id.in_(all_published_ids),
                    LessonProgress.is_completed.is_(True),
                )
            ).all()
        )

    course_progress_list: list[CourseProgressResponse] = []
    total_completed = 0
    total_published = 0

    for enrollment in enrollments:
        course = enrollment.course
        pub_ids = [lesson.id for lesson in course.lessons if lesson.is_published]
        done_ids = [lid for lid in pub_ids if lid in completed_set]
        total_c = len(pub_ids)
        done_c = len(done_ids)
        pct = round((done_c / total_c) * 100.0, 2) if total_c > 0 else 0.0

        course_progress_list.append(
            CourseProgressResponse(
                course_id=course.id,
                course_title=course.title,
                completed_lessons=done_c,
                total_lessons=total_c,
                progress_percent=pct,
                completed_lesson_ids=done_ids,
            )
        )
        total_completed += done_c
        total_published += total_c

    overall_percent = (
        round((total_completed / total_published) * 100.0, 2) if total_published > 0 else 0.0
    )

    recent_stmt = (
        select(LessonProgress, Lesson, Course)
        .join(Lesson, LessonProgress.lesson_id == Lesson.id)
        .join(Course, Lesson.course_id == Course.id)
        .where(
            LessonProgress.user_id == user.id,
            LessonProgress.is_completed.is_(True),
        )
        .order_by(LessonProgress.completed_at.desc())
        .limit(10)
    )
    recent_rows = db.execute(recent_stmt).all()
    recent_completed = [
        RecentCompletedLesson(
            lesson_id=lesson.id,
            lesson_title=lesson.title,
            course_id=course.id,
            course_title=course.title,
            completed_at=prog.completed_at or utcnow(),
        )
        for prog, lesson, course in recent_rows
    ]

    return MyProgressSummaryResponse(
        enrolled_courses_count=len(enrollments),
        total_completed_lessons=total_completed,
        overall_progress_percent=overall_percent,
        courses=course_progress_list,
        recent_completed=recent_completed,
    )

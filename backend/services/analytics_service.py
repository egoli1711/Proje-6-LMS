"""Analytics aggregation service using SQL-side aggregates and batched queries."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.schemas.analytics import (
    AdminAnalyticsResponse,
    InstructorAnalyticsResponse,
    InstructorCourseMetric,
    StudentAnalyticsResponse,
    StudentCourseSnapshot,
)
from backend.services.progress_service import get_my_progress
from models import (
    AIUsageLog,
    Course,
    Enrollment,
    LessonProgress,
    Quiz,
    QuizAttempt,
    User,
)


def get_admin_analytics(db: Session) -> AdminAnalyticsResponse:
    """Aggregate system-wide metrics directly in SQL for constant O(1) RAM usage."""
    total_users = int(db.scalar(select(func.count(User.id))) or 0)
    active_users = int(
        db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0
    )
    users_by_role = {
        str(role): int(cnt)
        for role, cnt in db.execute(
            select(User.role, func.count(User.id)).group_by(User.role)
        ).all()
    }

    total_courses = int(db.scalar(select(func.count(Course.id))) or 0)
    courses_by_status = {
        str(status): int(cnt)
        for status, cnt in db.execute(
            select(Course.status, func.count(Course.id)).group_by(Course.status)
        ).all()
    }

    total_enrollments = int(db.scalar(select(func.count(Enrollment.id))) or 0)
    total_quizzes = int(db.scalar(select(func.count(Quiz.id))) or 0)
    total_attempts = int(db.scalar(select(func.count(QuizAttempt.id))) or 0)

    total_ai_requests = int(db.scalar(select(func.count(AIUsageLog.id))) or 0)
    ai_by_feature = {
        str(feat): int(cnt)
        for feat, cnt in db.execute(
            select(AIUsageLog.feature, func.count(AIUsageLog.id)).group_by(AIUsageLog.feature)
        ).all()
    }
    ai_by_provider = {
        str(prov): int(cnt)
        for prov, cnt in db.execute(
            select(AIUsageLog.provider, func.count(AIUsageLog.id)).group_by(AIUsageLog.provider)
        ).all()
    }
    ai_by_status = {
        str(st): int(cnt)
        for st, cnt in db.execute(
            select(AIUsageLog.status, func.count(AIUsageLog.id)).group_by(AIUsageLog.status)
        ).all()
    }

    return AdminAnalyticsResponse(
        total_users=total_users,
        active_users=active_users,
        users_by_role=users_by_role,
        total_courses=total_courses,
        courses_by_status=courses_by_status,
        total_enrollments=total_enrollments,
        total_quizzes=total_quizzes,
        total_quiz_attempts=total_attempts,
        total_ai_requests=total_ai_requests,
        ai_by_feature=ai_by_feature,
        ai_by_provider=ai_by_provider,
        ai_by_status=ai_by_status,
    )


def get_instructor_analytics(db: Session, user: User) -> InstructorAnalyticsResponse:
    """Batch-fetch instructor course, enrollment, and progress metrics without N+1 queries."""
    stmt = (
        select(Course)
        .options(joinedload(Course.lessons), joinedload(Course.enrollments))
        .where(Course.instructor_id == user.id)
        .order_by(Course.created_at.desc())
    )
    courses = list(db.scalars(stmt).unique().all())
    course_ids = [c.id for c in courses]

    total_quizzes = 0
    if course_ids:
        total_quizzes = int(
            db.scalar(select(func.count(Quiz.id)).where(Quiz.course_id.in_(course_ids))) or 0
        )

    # Batch-fetch all completed published lessons across all owned courses in 1 query
    all_published_ids: list[int] = []
    all_enrolled_user_ids: set[int] = set()
    lesson_to_course: dict[int, int] = {}
    for course in courses:
        for lesson in course.lessons:
            if lesson.is_published:
                all_published_ids.append(lesson.id)
                lesson_to_course[lesson.id] = course.id
        for enrollment in course.enrollments:
            all_enrolled_user_ids.add(enrollment.user_id)

    completed_by_course_user: dict[tuple[int, int], int] = {}
    if all_published_ids and all_enrolled_user_ids:
        rows = db.execute(
            select(LessonProgress.lesson_id, LessonProgress.user_id).where(
                LessonProgress.lesson_id.in_(all_published_ids),
                LessonProgress.user_id.in_(list(all_enrolled_user_ids)),
                LessonProgress.is_completed.is_(True),
            )
        ).all()
        for lesson_id, user_id in rows:
            cid = lesson_to_course.get(lesson_id)
            if cid is not None:
                key = (cid, user_id)
                completed_by_course_user[key] = completed_by_course_user.get(key, 0) + 1

    metrics: list[InstructorCourseMetric] = []
    total_enrollments = 0
    published_courses = 0

    for course in courses:
        if course.status == "published":
            published_courses += 1
        enrollment_count = len(course.enrollments)
        total_enrollments += enrollment_count
        total_pub = sum(1 for lesson in course.lessons if lesson.is_published)

        avg_progress = 0.0
        if enrollment_count > 0 and total_pub > 0:
            per_student = [
                (completed_by_course_user.get((course.id, e.user_id), 0) / total_pub) * 100.0
                for e in course.enrollments
            ]
            avg_progress = round(sum(per_student) / enrollment_count, 2)

        metrics.append(
            InstructorCourseMetric(
                course_id=course.id,
                title=course.title,
                status=course.status,
                lesson_count=len(course.lessons),
                enrollment_count=enrollment_count,
                avg_progress_percent=avg_progress,
            )
        )

    return InstructorAnalyticsResponse(
        total_courses=len(courses),
        published_courses=published_courses,
        total_enrollments=total_enrollments,
        total_quizzes=total_quizzes,
        courses=metrics,
    )


def get_student_analytics(db: Session, user: User) -> StudentAnalyticsResponse:
    """Aggregate student progress and quiz performance using lightweight SQL queries."""
    progress_summary = get_my_progress(db, user)

    attempt_rows = db.execute(
        select(QuizAttempt.score, QuizAttempt.max_score).where(QuizAttempt.user_id == user.id)
    ).all()
    percentages = [
        (score / max_score) * 100.0
        for score, max_score in attempt_rows
        if max_score and max_score > 0
    ]
    avg_quiz = round(sum(percentages) / len(percentages), 2) if percentages else 0.0

    course_ids = [c.course_id for c in progress_summary.courses]
    categories: dict[int, str] = {}
    if course_ids:
        rows = db.execute(select(Course.id, Course.category).where(Course.id.in_(course_ids))).all()
        categories = {cid: cat for cid, cat in rows}

    snapshots = [
        StudentCourseSnapshot(
            course_id=c.course_id,
            course_title=c.course_title,
            category=categories.get(c.course_id, "General"),
            progress_percent=c.progress_percent,
            completed_lessons=c.completed_lessons,
            total_lessons=c.total_lessons,
        )
        for c in progress_summary.courses
    ]

    return StudentAnalyticsResponse(
        enrolled_courses_count=progress_summary.enrolled_courses_count,
        completed_lessons_count=progress_summary.total_completed_lessons,
        average_quiz_score_percent=avg_quiz,
        overall_progress_percent=progress_summary.overall_progress_percent,
        courses=snapshots,
        recent_quiz_count=len(attempt_rows),
    )

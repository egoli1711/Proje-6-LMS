"""Pydantic schemas for role-specific analytics dashboards."""

from __future__ import annotations

from pydantic import BaseModel


class AdminAnalyticsResponse(BaseModel):
    total_users: int
    active_users: int
    users_by_role: dict[str, int]
    total_courses: int
    courses_by_status: dict[str, int]
    total_enrollments: int
    total_quizzes: int
    total_quiz_attempts: int
    total_ai_requests: int
    ai_by_feature: dict[str, int]
    ai_by_provider: dict[str, int]
    ai_by_status: dict[str, int]


class InstructorCourseMetric(BaseModel):
    course_id: int
    title: str
    status: str
    lesson_count: int
    enrollment_count: int
    avg_progress_percent: float


class InstructorAnalyticsResponse(BaseModel):
    total_courses: int
    published_courses: int
    total_enrollments: int
    total_quizzes: int
    courses: list[InstructorCourseMetric]


class StudentCourseSnapshot(BaseModel):
    course_id: int
    course_title: str
    category: str
    progress_percent: float
    completed_lessons: int
    total_lessons: int


class StudentAnalyticsResponse(BaseModel):
    enrolled_courses_count: int
    completed_lessons_count: int
    average_quiz_score_percent: float
    overall_progress_percent: float
    courses: list[StudentCourseSnapshot]
    recent_quiz_count: int

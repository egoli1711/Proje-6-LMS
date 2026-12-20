"""Pydantic schemas for learning progress."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class CourseProgressResponse(BaseModel):
    course_id: int
    course_title: str
    completed_lessons: int
    total_lessons: int
    progress_percent: float
    completed_lesson_ids: list[int]


class LessonCompleteResponse(BaseModel):
    lesson_id: int
    course_id: int
    is_completed: bool
    completed_at: datetime
    course_progress_percent: float
    completed_lessons: int
    total_lessons: int


class RecentCompletedLesson(BaseModel):
    lesson_id: int
    lesson_title: str
    course_id: int
    course_title: str
    completed_at: datetime


class MyProgressSummaryResponse(BaseModel):
    enrolled_courses_count: int
    total_completed_lessons: int
    overall_progress_percent: float
    courses: list[CourseProgressResponse]
    recent_completed: list[RecentCompletedLesson]

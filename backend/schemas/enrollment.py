"""Pydantic schemas for enrollments."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EnrollmentCreate(BaseModel):
    course_id: int


class EnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    course_id: int
    enrolled_at: datetime
    status: str


class MyEnrollmentResponse(BaseModel):
    id: int
    user_id: int
    course_id: int
    course_title: str
    course_category: str
    course_level: str
    course_status: str
    instructor_name: str
    thumbnail_url: str | None
    enrolled_at: datetime
    status: str
    total_lessons: int = 0
    completed_lessons: int = 0
    progress_percent: float = 0.0


class CourseEnrollmentStudentResponse(BaseModel):
    enrollment_id: int
    user_id: int
    full_name: str
    email: str
    enrolled_at: datetime
    status: str
    completed_lessons: int = 0
    total_lessons: int = 0
    progress_percent: float = 0.0

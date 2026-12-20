"""Pydantic schemas for courses."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CourseStatus = Literal["draft", "published", "archived"]
CourseLevel = Literal["beginner", "intermediate", "advanced"]


class CourseCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    description: str = Field(default="", max_length=5000)
    category: str = Field(default="General", min_length=2, max_length=100)
    level: CourseLevel = "beginner"
    thumbnail_url: str | None = Field(default=None, max_length=500)
    status: CourseStatus = "draft"


class CourseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    level: CourseLevel | None = None
    thumbnail_url: str | None = Field(default=None, max_length=500)
    status: CourseStatus | None = None


class CourseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    category: str
    level: str
    instructor_id: int
    instructor_name: str
    thumbnail_url: str | None
    status: str
    lesson_count: int = 0
    created_at: datetime
    updated_at: datetime

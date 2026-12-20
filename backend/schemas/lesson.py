"""Pydantic schemas for lessons."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LessonCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(default="", max_length=50000)
    video_url: str | None = Field(default=None, max_length=500)
    document_url: str | None = Field(default=None, max_length=500)
    position: int = Field(default=1, ge=1)
    is_published: bool = True


class LessonUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    content: str | None = Field(default=None, max_length=50000)
    video_url: str | None = Field(default=None, max_length=500)
    document_url: str | None = Field(default=None, max_length=500)
    position: int | None = Field(default=None, ge=1)
    is_published: bool | None = None


class LessonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    title: str
    content: str
    video_url: str | None
    document_url: str | None
    position: int
    is_published: bool
    created_at: datetime
    updated_at: datetime

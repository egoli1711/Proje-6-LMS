"""Pydantic schemas for user profile and admin user management."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

UserRole = Literal["admin", "instructor", "student"]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: UserRole
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserProfileUpdate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)


class UserAdminUpdate(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None

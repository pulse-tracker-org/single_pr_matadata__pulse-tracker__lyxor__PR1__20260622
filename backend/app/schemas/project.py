"""
Pydantic schemas for Project CRUD operations.
"""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    key: str = Field(
        ...,
        min_length=2,
        max_length=20,
        description="Short identifier like 'ENG', 'DESIGN'",
    )
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = Field(default=None, max_length=100)


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    key: str | None = Field(default=None, min_length=2, max_length=20)
    description: str | None = Field(default=None, max_length=2000)
    category: str | None = None
    is_archived: bool | None = None


class ProjectRead(BaseModel):
    id: int
    organization_id: int
    name: str
    key: str
    description: str | None
    category: str | None
    is_archived: bool = False
    created_at: datetime
    updated_at: datetime | None = None

    class Config:
        from_attributes = True


class ProjectWithTaskCount(BaseModel):
    """Extended project read model with task statistics."""
    id: int
    organization_id: int
    name: str
    key: str
    description: str | None
    category: str | None
    is_archived: bool = False
    created_at: datetime
    updated_at: datetime | None = None
    total_tasks: int = 0
    completed_tasks: int = 0
    in_progress_tasks: int = 0
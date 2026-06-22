"""
Pydantic schemas for Organization and Membership operations.
"""
from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field

from app.models.organization import OrgRole
from app.schemas.auth import UserRead


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(
        ...,
        min_length=1,
        max_length=100,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
    )


class OrganizationRead(BaseModel):
    id: int
    name: str
    slug: str
    created_at: datetime | None = None
    updated_at: datetime | None = None
    # Exposing billing info in the response
    billing_email: str | None = None
    plan_tier: str = "free"

    class Config:
        from_attributes = True


class MembershipRead(BaseModel):
    id: int
    role: OrgRole
    user: UserRead
    user_email: str | None = None
    created_at: datetime | None = None

    class Config:
        from_attributes = True


class MemberInvite(BaseModel):
    email: str = Field(..., max_length=255)
    role: OrgRole = OrgRole.MEMBER


class MemberRoleUpdate(BaseModel):
    role: OrgRole


class OrganizationStatistics(BaseModel):
    member_count: int
    admin_count: int
    project_count: int = 0
    task_count: int = 0
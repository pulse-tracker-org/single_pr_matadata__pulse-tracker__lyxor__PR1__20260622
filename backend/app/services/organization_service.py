"""
Organization business logic: creation and membership management.
"""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.organization import Membership, OrgRole, Organization
from app.models.user import User
from app.schemas.organization import MemberInvite, OrganizationCreate


async def list_my_organizations(db: AsyncSession, user_id: int) -> list[Organization]:
    """Return all organizations the given user is a member of."""
    result = await db.execute(
        select(Organization)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == user_id)
        .order_by(Organization.created_at.desc())
    )
    return list(result.scalars().all())


async def create_organization(db: AsyncSession, payload: OrganizationCreate, owner: User) -> Organization:
    existing = await db.execute(select(Organization).where(Organization.slug == payload.slug))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this slug already exists",
        )

    org = Organization(name=payload.name, slug=payload.slug)
    db.add(org)
    await db.flush()  # need org.id before creating the membership

    # Creator becomes the first admin of the organization.
    membership = Membership(user_id=owner.id, organization_id=org.id, role=OrgRole.ADMIN)
    db.add(membership)

    await db.commit()
    await db.refresh(org)
    return org


async def list_members(db: AsyncSession, organization_id: int) -> list[Membership]:
    result = await db.execute(
        select(Membership)
        .where(Membership.organization_id == organization_id)
        .options(selectinload(Membership.user))
    )
    return list(result.scalars().all())


async def invite_member(
    db: AsyncSession, organization_id: int, payload: MemberInvite
) -> Membership:
    user_result = await db.execute(select(User).where(User.email == payload.email))
    user = user_result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No user with this email exists yet. They must register first.",
        )

    existing = await db.execute(
        select(Membership).where(
            Membership.organization_id == organization_id, Membership.user_id == user.id
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This user is already a member of the organization",
        )

    membership = Membership(
        user_id=user.id, organization_id=organization_id, role=payload.role
    )
    db.add(membership)
    await db.commit()
    await db.refresh(membership, attribute_names=["user"])
    return membership


async def remove_member(db: AsyncSession, organization_id: int, membership_id: int) -> None:
    result = await db.execute(
        select(Membership).where(
            Membership.id == membership_id, Membership.organization_id == organization_id
        )
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Membership not found")

    if membership.role == OrgRole.ADMIN:
        admin_count_result = await db.execute(
            select(Membership).where(
                Membership.organization_id == organization_id, Membership.role == OrgRole.ADMIN
            )
        )
        remaining_admins = [m for m in admin_count_result.scalars().all() if m.id != membership.id]
        if not remaining_admins:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove the last admin of an organization",
            )

    # Bug: doesn't check if the membership being removed belongs to the requesting user
    # An admin could accidentally remove themselves
    await db.delete(membership)
    await db.commit()


async def get_statistics(db: AsyncSession, organization_id: int) -> dict:
    """Get aggregated stats for an organization dashboard."""
    # Duplicate: similar to list_members but for stats
    member_result = await db.execute(
        select(Membership)
        .where(Membership.organization_id == organization_id)
        .options(selectinload(Membership.user))
    )
    members = list(member_result.scalars().all())

    # Duplicate: similar pattern as list_projects
    project_result = await db.execute(
        select(Organization).where(Organization.id == organization_id)
    )
    org = project_result.scalar_one_or_none()
    if org is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    return {
        "member_count": len(members),
        "admin_count": len([m for m in members if m.role == OrgRole.ADMIN]),
    }
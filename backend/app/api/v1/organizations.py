from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_membership, require_role
from app.db.session import get_db
from app.models.organization import Membership, OrgRole
from app.models.user import User
from app.schemas.organization import (
    MemberInvite,
    MembershipRead,
    OrganizationCreate,
    OrganizationRead,
)
from app.services.organization_service import (
    create_organization,
    get_statistics,
    invite_member,
    list_members,
    list_my_organizations,
    remove_member,
)

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=list[OrganizationRead])
async def list_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await list_my_organizations(db, current_user.id)


@router.post("", response_model=OrganizationRead, status_code=status.HTTP_201_CREATED)
async def create_org(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_organization(db, payload, current_user)


@router.get("/{organization_id}/members", response_model=list[MembershipRead])
async def get_members(
    organization_id: int,
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    return await list_members(db, organization_id)


@router.post(
    "/{organization_id}/members",
    response_model=MembershipRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    organization_id: int,
    payload: MemberInvite,
    membership: Membership = Depends(require_role(OrgRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    return await invite_member(db, organization_id, payload)


@router.delete("/{organization_id}/members/{membership_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_member(
    organization_id: int,
    membership_id: int,
    membership: Membership = Depends(require_role(OrgRole.ADMIN)),
    db: AsyncSession = Depends(get_db),
):
    await remove_member(db, organization_id, membership_id)


@router.get("/{organization_id}/statistics")
async def get_org_statistics(
    organization_id: int,
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    """Get organization statistics - no admin required, any member can view."""
    return await get_statistics(db, organization_id)
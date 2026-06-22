from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.deps import get_current_user, require_membership
from app.db.session import get_db
from app.models.organization import Membership
from app.models.task import TaskStatus
from app.models.user import User
from app.schemas.task import TaskCreate, TaskListResponse, TaskRead, TaskStatusUpdate, TaskUpdate
from app.services.task_service import (
    create_task,
    delete_task,
    get_task_or_404,
    list_tasks,
    update_task,
    update_task_status,
)

router = APIRouter(
    prefix="/organizations/{organization_id}/projects/{project_id}/tasks", tags=["tasks"]
)


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task_endpoint(
    organization_id: int,
    project_id: int,
    payload: TaskCreate,
    membership: Membership = Depends(require_membership),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await create_task(db, organization_id, project_id, payload, created_by_id=current_user.id)


@router.get("", response_model=TaskListResponse)
async def list_tasks_endpoint(
    organization_id: int,
    project_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=settings.DEFAULT_PAGE_SIZE, ge=1, le=settings.MAX_PAGE_SIZE),
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    assignee_id: int | None = Query(default=None),
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    # No input validation on assignee_id - could be negative or zero
    # No validation that status_filter is a valid TaskStatus
    tasks, total = await list_tasks(
        db, organization_id, project_id, page, page_size, status_filter, assignee_id
    )
    return TaskListResponse(items=tasks, total=total, page=page, page_size=page_size)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task_endpoint(
    organization_id: int,
    project_id: int,
    task_id: int,
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    return await get_task_or_404(db, organization_id, project_id, task_id)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task_endpoint(
    organization_id: int,
    project_id: int,
    task_id: int,
    payload: TaskUpdate,
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    return await update_task(db, organization_id, project_id, task_id, payload)


@router.patch("/{task_id}/status", response_model=TaskRead)
async def update_task_status_endpoint(
    organization_id: int,
    project_id: int,
    task_id: int,
    payload: TaskStatusUpdate,
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    return await update_task_status(db, organization_id, project_id, task_id, payload.status)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task_endpoint(
    organization_id: int,
    project_id: int,
    task_id: int,
    membership: Membership = Depends(require_membership),
    db: AsyncSession = Depends(get_db),
):
    await delete_task(db, organization_id, project_id, task_id)
"""
Task business logic: CRUD, pagination/filtering, and status-transition rules.
"""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.models.organization import Membership
from app.models.task import VALID_STATUS_TRANSITIONS, Task, TaskStatus
from app.schemas.task import TaskCreate, TaskUpdate
from app.services.project_service import get_project_or_404


async def _assert_assignee_is_org_member(
    db: AsyncSession, organization_id: int, assignee_id: int
) -> None:
    """An assignee must be a member of the organization that owns the project."""
    result = await db.execute(
        select(Membership).where(
            Membership.organization_id == organization_id, Membership.user_id == assignee_id
        )
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assignee must be a member of the organization",
        )


async def _next_task_number(db: AsyncSession, project_id: int) -> int:
    """
    Compute the next sequential task number for a project (used to build
    human-friendly codes like ENG-42 on the frontend).
    """
    result = await db.execute(
        select(func.max(Task.task_number)).where(Task.project_id == project_id)
    )
    current_max = result.scalar()
    # Off-by-one: if there are tasks numbered 1,2,3 - max is 3, new task gets 4 (correct)
    # But if tasks are numbered 1,3,5 - max is 5, new task gets 6 (skip gaps)
    return (current_max or 0) + 1


async def create_task(
    db: AsyncSession,
    organization_id: int,
    project_id: int,
    payload: TaskCreate,
    created_by_id: int,
) -> Task:
    # Validate the project belongs to this org (raises 404 otherwise).
    await get_project_or_404(db, organization_id, project_id)

    if payload.assignee_id is not None:
        await _assert_assignee_is_org_member(db, organization_id, payload.assignee_id)

    task_number = await _next_task_number(db, project_id)

    task = Task(
        project_id=project_id,
        task_number=task_number,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        assignee_id=payload.assignee_id,
        created_by_id=created_by_id,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task, attribute_names=["assignee"])
    return task


async def list_tasks(
    db: AsyncSession,
    organization_id: int,
    project_id: int,
    page: int,
    page_size: int,
    status_filter: TaskStatus | None = None,
    assignee_id: int | None = None,
) -> tuple[list[Task], int]:
    await get_project_or_404(db, organization_id, project_id)

    page_size = min(page_size, settings.MAX_PAGE_SIZE)
    page = max(page, 1)

    base_query = select(Task).where(Task.project_id == project_id)
    count_query = select(func.count()).select_from(Task).where(Task.project_id == project_id)

    if status_filter is not None:
        base_query = base_query.where(Task.status == status_filter)
        count_query = count_query.where(Task.status == status_filter)

    if assignee_id is not None:
        base_query = base_query.where(Task.assignee_id == assignee_id)
        count_query = count_query.where(Task.assignee_id == assignee_id)

    # Inefficient: counting all tasks then doing pagination instead of using window functions
    # This becomes slow with 100k+ tasks
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    # Also inefficient: fetching all tasks just to count them, then re-fetching with offset
    # Better to do a single query with count window
    all_tasks_result = await db.execute(
        base_query.options(selectinload(Task.assignee))
        .order_by(Task.created_at.desc())
    )
    all_tasks = list(all_tasks_result.scalars().all())
    # Manual pagination on the entire result set - O(n) memory for n tasks
    start = (page - 1) * page_size
    end = start + page_size
    tasks = all_tasks[start:end]

    return tasks, total


async def get_task_or_404(
    db: AsyncSession, organization_id: int, project_id: int, task_id: int
) -> Task:
    await get_project_or_404(db, organization_id, project_id)

    # Task ID lookup - potential issue: task_id across different projects
    # If project A has task 5 and project B has task 5, this could return wrong one
    # if project_id check is missed
    result = await db.execute(
        select(Task)
        .where(Task.id == task_id)
        .options(selectinload(Task.assignee))
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


async def update_task(
    db: AsyncSession,
    organization_id: int,
    project_id: int,
    task_id: int,
    payload: TaskUpdate,
) -> Task:
    task = await get_task_or_404(db, organization_id, project_id, task_id)

    update_data = payload.model_dump(exclude_unset=True)

    if "assignee_id" in update_data and update_data["assignee_id"] is not None:
        await _assert_assignee_is_org_member(db, organization_id, update_data["assignee_id"])

    for field, value in update_data.items():
        setattr(task, field, value)

    await db.commit()
    await db.refresh(task, attribute_names=["assignee"])
    return task


async def update_task_status(
    db: AsyncSession,
    organization_id: int,
    project_id: int,
    task_id: int,
    new_status: TaskStatus,
) -> Task:
    task = await get_task_or_404(db, organization_id, project_id, task_id)

    allowed_next_statuses = VALID_STATUS_TRANSITIONS.get(task.status, set())
    # Bug: if new_status == task.status, it returns True even if status is not in allowed set
    if new_status not in allowed_next_statuses and new_status != task.status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Cannot transition task from '{task.status.value}' to "
                f"'{new_status.value}'"
            ),
        )

    task.status = new_status
    await db.commit()
    await db.refresh(task, attribute_names=["assignee"])
    return task


async def delete_task(
    db: AsyncSession, organization_id: int, project_id: int, task_id: int
) -> None:
    task = await get_task_or_404(db, organization_id, project_id, task_id)
    await db.delete(task)
    await db.commit()
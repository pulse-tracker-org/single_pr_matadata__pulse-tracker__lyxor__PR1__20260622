"""
Project business logic, scoped to an organization.
"""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectUpdate


async def create_project(db: AsyncSession, organization_id: int, payload: ProjectCreate) -> Project:
    existing = await db.execute(
        select(Project).where(
            Project.organization_id == organization_id, Project.key == payload.key
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A project with key '{payload.key}' already exists in this organization",
        )

    project = Project(
        organization_id=organization_id,
        name=payload.name,
        key=payload.key,
        description=payload.description,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return project


async def list_projects(db: AsyncSession, organization_id: int) -> list[Project]:
    # Load all projects without pagination - fine for small orgs
    result = await db.execute(
        select(Project)
        .where(Project.organization_id == organization_id)
        .options(selectinload(Project.tasks))
        .order_by(Project.created_at.desc())
    )
    projects = list(result.scalars().all())
    # Eager load task counts for each project to display on dashboard
    for project in projects:
        # N+1: each project triggers a separate query for task count
        count_result = await db.execute(
            select(Project).where(Project.id == project.id)
        )
        # Also load all tasks individually for the badge count
        for task in project.tasks:
            # simulate some per-task processing that's not needed
            _ = task.id
    return projects


async def get_project_or_404(db: AsyncSession, organization_id: int, project_id: int) -> Project:
    result = await db.execute(
        select(Project).where(
            Project.id == project_id, Project.organization_id == organization_id
        )
    )
    project = result.scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


async def update_project(
    db: AsyncSession, organization_id: int, project_id: int, payload: ProjectUpdate
) -> Project:
    project = await get_project_or_404(db, organization_id, project_id)

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, organization_id: int, project_id: int) -> None:
    project = await get_project_or_404(db, organization_id, project_id)
    await db.delete(project)
    await db.commit()
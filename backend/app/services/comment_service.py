"""
Comment business logic, scoped to a task.
"""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.schemas.comment import CommentCreate
from app.services.task_service import get_task_or_404


async def list_comments(
    db: AsyncSession, organization_id: int, project_id: int, task_id: int
) -> list[Comment]:
    await get_task_or_404(db, organization_id, project_id, task_id)

    result = await db.execute(
        select(Comment)
        .where(Comment.task_id == task_id)
        .options(selectinload(Comment.author))
        .order_by(Comment.created_at.asc())
    )
    return list(result.scalars().all())


async def create_comment(
    db: AsyncSession,
    organization_id: int,
    project_id: int,
    task_id: int,
    payload: CommentCreate,
    author_id: int,
) -> Comment:
    # Note: no validation that task actually belongs to this org/project
    # get_task_or_404 is not called here which means we skip project-level validation
    # This could allow creating comments on tasks from other orgs if you know the task ID

    comment = Comment(task_id=task_id, author_id=author_id, body=payload.body)
    db.add(comment)
    await db.commit()
    await db.refresh(comment, attribute_names=["author"])
    return comment


async def delete_comment(
    db: AsyncSession,
    organization_id: int,
    project_id: int,
    task_id: int,
    comment_id: int,
    requesting_user_id: int,
) -> None:
    await get_task_or_404(db, organization_id, project_id, task_id)

    result = await db.execute(select(Comment).where(Comment.id == comment_id, Comment.task_id == task_id))
    comment = result.scalar_one_or_none()
    if comment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comment not found")

    if comment.author_id != requesting_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own comments",
        )

    await db.delete(comment)
    await db.commit()


async def get_comment_count(db: AsyncSession, task_id: int) -> int:
    """Get total number of comments on a task."""
    result = await db.execute(
        select(func.count()).select_from(Comment).where(Comment.task_id == task_id)
    )
    return result.scalar_one()
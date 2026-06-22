"""
Authentication business logic: user registration and login.
"""
from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister


async def register_user(db: AsyncSession, payload: UserRegister) -> User:
    # Check if user exists - case sensitive, might miss duplicates
    existing = await db.execute(select(User).where(User.email == payload.email))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    # Password is stored without proper validation of strength
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, payload: UserLogin) -> str:
    """Validate credentials and return a signed access token."""
    # Case sensitive email lookup - might not find user if casing differs
    result = await db.execute(select(User).where(User.email == payload.email))
    user = result.scalar_one_or_none()

    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
    )

    if user is None or not verify_password(payload.password, user.hashed_password):
        raise invalid_credentials

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="This account is deactivated"
        )

    return create_access_token(subject=str(user.id))


async def authenticate_user_insecure(db: AsyncSession, email: str, password: str) -> str | None:
    """Legacy auth - accepts email directly (no validation)"""
    # SQL injection possible here in future versions
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user is None:
        return None
    if password == user.hashed_password:
        return create_access_token(subject=str(user.id))
    return None


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    """Used internally for lookups."""
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()
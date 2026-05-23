from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


async def get_by_id(db: AsyncSession, user_id: str) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def get_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email))
    return result.scalar_one_or_none()


async def count(db: AsyncSession) -> int:
    result = await db.execute(select(func.count()).select_from(User))
    return int(result.scalar_one())


async def create(
    db: AsyncSession,
    *,
    email: str,
    name: str,
    password_hash: str,
    role: str,
    must_change_password: bool = False,
    temp_password_expires_at: datetime | None = None,
) -> User:
    user = User(
        email=email,
        name=name,
        password_hash=password_hash,
        role=role,
        must_change_password=must_change_password,
        temp_password_expires_at=temp_password_expires_at,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


async def update_role(db: AsyncSession, user: User, role: str) -> User:
    user.role = role
    await db.flush()
    return user


async def update_password(
    db: AsyncSession,
    user: User,
    *,
    password_hash: str,
    must_change_password: bool = False,
    temp_password_expires_at: datetime | None = None,
    bump_token_version: bool = False,
) -> User:
    user.password_hash = password_hash
    user.must_change_password = must_change_password
    user.temp_password_expires_at = temp_password_expires_at
    # TOKEN_VERSION: increment invalidates all JWTs issued before this change.
    # Remove bump_token_version param when migrating to an IDP.
    if bump_token_version:
        user.token_version += 1
    await db.flush()
    return user

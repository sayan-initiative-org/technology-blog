from __future__ import annotations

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
) -> User:
    user = User(email=email, name=name, password_hash=password_hash, role=role)
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user

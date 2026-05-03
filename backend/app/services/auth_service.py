from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.dao import user_dao
from app.models.user import User
from app.services.exceptions import ConflictError, ValidationError


async def signup(
    db: AsyncSession, *, name: str, email: str, password: str
) -> tuple[User, str]:
    """
    Register a new user. The first user to sign up is auto-promoted to admin
    so the system has a bootstrap administrator.

    Raises:
        ConflictError: email is already registered.
    """
    normalized_email = email.strip().lower()

    existing = await user_dao.get_by_email(db, normalized_email)
    if existing is not None:
        raise ConflictError("Email already registered")

    role = "admin" if await user_dao.count(db) == 0 else "user"

    try:
        user = await user_dao.create(
            db,
            email=normalized_email,
            name=name.strip(),
            password_hash=hash_password(password),
            role=role,
        )
    except IntegrityError as exc:  # race: two concurrent signups
        await db.rollback()
        raise ConflictError("Email already registered") from exc

    token = create_access_token(user_id=user.id, role=user.role)
    return user, token


async def login(
    db: AsyncSession, *, email: str, password: str
) -> tuple[User, str]:
    """
    Verify credentials and issue a JWT.

    Raises:
        ValidationError: credentials are invalid (caller maps to 401).
    """
    normalized_email = email.strip().lower()
    user = await user_dao.get_by_email(db, normalized_email)
    if user is None or not verify_password(password, user.password_hash):
        raise ValidationError("Invalid email or password")

    token = create_access_token(user_id=user.id, role=user.role)
    return user, token


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    return await user_dao.get_by_id(db, user_id)

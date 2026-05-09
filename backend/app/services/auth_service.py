from __future__ import annotations

from datetime import datetime, timezone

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
        ValidationError: temp password has expired (caller maps to 401).
    """
    normalized_email = email.strip().lower()
    user = await user_dao.get_by_email(db, normalized_email)
    if user is None or not verify_password(password, user.password_hash):
        raise ValidationError("Invalid email or password")

    # Check temp password expiry for contributors
    if (
        user.role == "contributor"
        and user.must_change_password
        and user.temp_password_expires_at is not None
        and user.temp_password_expires_at < datetime.now(timezone.utc)
    ):
        raise ValidationError("Temporary password has expired — contact the admin")

    token = create_access_token(
        user_id=user.id,
        role=user.role,
        must_change_password=user.must_change_password,
    )
    return user, token


async def change_contributor_password(
    db: AsyncSession, *, user: User, new_password: str
) -> tuple[User, str]:
    """
    Replace the contributor's password and clear the must_change_password flag.
    Issues a fresh JWT with mcp=False.

    Raises:
        ValidationError: new password is the same as the current password hash check.
    """
    if verify_password(new_password, user.password_hash):
        raise ValidationError("New password must differ from the current password")

    user = await user_dao.update_password(
        db,
        user,
        password_hash=hash_password(new_password),
        must_change_password=False,
        temp_password_expires_at=None,
    )
    token = create_access_token(user_id=user.id, role=user.role, must_change_password=False)
    return user, token


async def update_contributor_password(
    db: AsyncSession, *, user: User, current_password: str, new_password: str
) -> tuple[User, str]:
    """
    Voluntary password change for a logged-in contributor. Requires the current
    password to be correct before updating.

    Raises:
        ValidationError: current password is wrong.
        ValidationError: new password is the same as the current one.
    """
    if not verify_password(current_password, user.password_hash):
        raise ValidationError("Current password is incorrect")

    if verify_password(new_password, user.password_hash):
        raise ValidationError("New password must differ from the current password")

    user = await user_dao.update_password(
        db,
        user,
        password_hash=hash_password(new_password),
        must_change_password=False,
        temp_password_expires_at=None,
    )
    token = create_access_token(user_id=user.id, role=user.role, must_change_password=False)
    return user, token


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    return await user_dao.get_by_id(db, user_id)

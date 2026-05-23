from __future__ import annotations

import logging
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

logger = logging.getLogger(__name__)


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
        logger.warning("Signup rejected: email already registered email=%s", normalized_email)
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
        logger.warning("Signup race condition: email=%s", normalized_email)
        raise ConflictError("Email already registered") from exc

    logger.info("User signed up: user_id=%s role=%s", user.id, role)
    token = create_access_token(user_id=user.id, role=user.role, token_version=user.token_version)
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
        logger.warning("Login failed: invalid credentials email=%s", normalized_email)
        raise ValidationError("Invalid email or password")

    # Check temp password expiry for contributors
    if (
        user.role == "contributor"
        and user.must_change_password
        and user.temp_password_expires_at is not None
        and user.temp_password_expires_at < datetime.now(timezone.utc)
    ):
        logger.warning("Login failed: temp password expired user_id=%s", user.id)
        raise ValidationError("Temporary password has expired — contact the admin")

    logger.info("User logged in: user_id=%s role=%s", user.id, user.role)
    token = create_access_token(
        user_id=user.id,
        role=user.role,
        must_change_password=user.must_change_password,
        token_version=user.token_version,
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
        logger.warning("Password change rejected: same as current user_id=%s", user.id)
        raise ValidationError("New password must differ from the current password")

    user = await user_dao.update_password(
        db,
        user,
        password_hash=hash_password(new_password),
        must_change_password=False,
        temp_password_expires_at=None,
    )
    logger.info("Contributor first-login password changed: user_id=%s", user.id)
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
        logger.warning("Password update rejected: wrong current password user_id=%s", user.id)
        raise ValidationError("Current password is incorrect")

    if verify_password(new_password, user.password_hash):
        logger.warning("Password update rejected: same as current user_id=%s", user.id)
        raise ValidationError("New password must differ from the current password")

    user = await user_dao.update_password(
        db,
        user,
        password_hash=hash_password(new_password),
        must_change_password=False,
        temp_password_expires_at=None,
    )
    logger.info("Contributor password updated: user_id=%s", user.id)
    token = create_access_token(user_id=user.id, role=user.role, must_change_password=False)
    return user, token


async def update_admin_password(
    db: AsyncSession, *, user: User, current_password: str, new_password: str
) -> tuple[User, str]:
    """
    Voluntary password change for admin/super_admin. Verifies current password,
    rejects same-password submissions, increments token_version to invalidate
    all other active sessions.

    Raises:
        ValidationError: current password is wrong or new password equals current.
    """
    if not verify_password(current_password, user.password_hash):
        logger.warning("Password update rejected: wrong current password user_id=%s", user.id)
        raise ValidationError("Current password is incorrect")

    if verify_password(new_password, user.password_hash):
        logger.warning("Password update rejected: same as current user_id=%s", user.id)
        raise ValidationError("New password must differ from the current password")

    user = await user_dao.update_password(
        db,
        user,
        password_hash=hash_password(new_password),
        must_change_password=False,
        temp_password_expires_at=None,
        bump_token_version=True,
    )
    logger.info("Admin password updated: user_id=%s", user.id)
    # TOKEN_VERSION: pass updated token_version so the new JWT carries the incremented tv claim.
    token = create_access_token(
        user_id=user.id,
        role=user.role,
        must_change_password=False,
        token_version=user.token_version,
    )
    return user, token


async def get_user_by_id(db: AsyncSession, user_id: str) -> User | None:
    return await user_dao.get_by_id(db, user_id)

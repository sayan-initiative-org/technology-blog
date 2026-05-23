from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import JWTError, decode_access_token
from app.models.user import User
from app.services import auth_service

_UNAUTHORIZED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail={"code": "unauthorized", "message": "Invalid or missing token"},
    headers={"WWW-Authenticate": "Bearer"},
)

_FORBIDDEN = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail={"code": "forbidden", "message": "Admin access required"},
)

_FORBIDDEN_SUPER = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail={"code": "forbidden", "message": "Super-admin access required"},
)

_FORBIDDEN_CONTRIBUTOR = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail={"code": "forbidden", "message": "Contributor access required"},
)

_MUST_CHANGE_PASSWORD = HTTPException(
    status_code=status.HTTP_403_FORBIDDEN,
    detail={"code": "must_change_password", "message": "You must change your password before continuing"},
)

_TEMP_PASSWORD_EXPIRED = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail={"code": "temp_password_expired", "message": "Temporary password has expired — contact the admin"},
    headers={"WWW-Authenticate": "Bearer"},
)


def _extract_bearer(authorization: str | None) -> str:
    if not authorization:
        raise _UNAUTHORIZED
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise _UNAUTHORIZED
    return token


async def get_current_user(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Resolve the bearer token to a User. Raises 401 if the token is missing,
    malformed, expired, or refers to a user that no longer exists.
    """
    token = _extract_bearer(authorization)

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise _UNAUTHORIZED

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise _UNAUTHORIZED

    user = await auth_service.get_user_by_id(db, sub)
    if user is None:
        raise _UNAUTHORIZED
    # TOKEN_VERSION: reject JWTs issued before a password change.
    # Remove when migrating to an IDP (e.g. Auth0, Cognito).
    if payload.get("tv", 0) < user.token_version:
        raise _UNAUTHORIZED
    return user


async def require_admin(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """
    Authorize an admin or super_admin caller. Accepts either:
      1. A JWT issued by /auth/login whose user has role == "admin" or "super_admin".
      2. The legacy static `ADMIN_TOKEN` (transition shim).

    Returns the User on JWT auth, or None when the legacy static token was accepted.
    """
    token = _extract_bearer(authorization)

    # Legacy ADMIN_TOKEN fallback
    if settings.admin_token and token == settings.admin_token:
        return None

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise _UNAUTHORIZED

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise _UNAUTHORIZED

    user = await auth_service.get_user_by_id(db, sub)
    if user is None:
        raise _UNAUTHORIZED
    if user.role not in ("admin", "super_admin"):
        raise _FORBIDDEN
    return user


async def require_admin_jwt(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Authorize admin/super_admin via JWT only (no legacy static token).
    Used for self-service account operations where the caller identity must
    be a real DB-backed user (e.g. password change).
    """
    token = _extract_bearer(authorization)

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise _UNAUTHORIZED

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise _UNAUTHORIZED

    user = await auth_service.get_user_by_id(db, sub)
    if user is None:
        raise _UNAUTHORIZED
    # TOKEN_VERSION: reject stale JWTs after a password change.
    # Remove when migrating to an IDP.
    if payload.get("tv", 0) < user.token_version:
        raise _UNAUTHORIZED
    if user.role not in ("admin", "super_admin"):
        raise _FORBIDDEN
    return user


async def require_super_admin(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Authorize the singleton super-admin. Requires role == "super_admin" in DB.
    Rejects the legacy ADMIN_TOKEN and all other roles.
    """
    token = _extract_bearer(authorization)

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise _UNAUTHORIZED

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise _UNAUTHORIZED

    user = await auth_service.get_user_by_id(db, sub)
    if user is None:
        raise _UNAUTHORIZED
    if user.role != "super_admin":
        raise _FORBIDDEN_SUPER
    return user


async def require_contributor(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Authorize a contributor. Checks role == "contributor" in DB and that the
    must_change_password flag is False (enforced via JWT claim). Also validates
    that temp_password_expires_at has not lapsed.
    """
    token = _extract_bearer(authorization)

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise _UNAUTHORIZED

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise _UNAUTHORIZED

    user = await auth_service.get_user_by_id(db, sub)
    if user is None:
        raise _UNAUTHORIZED
    if user.role != "contributor":
        raise _FORBIDDEN_CONTRIBUTOR

    # Temp password expired (account not yet activated)
    if (
        user.temp_password_expires_at is not None
        and user.temp_password_expires_at < datetime.now(timezone.utc)
        and user.must_change_password
    ):
        raise _TEMP_PASSWORD_EXPIRED

    # Contributor must complete password change before accessing other routes
    if payload.get("mcp", False):
        raise _MUST_CHANGE_PASSWORD

    return user


async def require_contributor_or_change_password(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Like require_contributor but allows the must_change_password state through.
    Used exclusively on the change-password endpoint itself.
    """
    token = _extract_bearer(authorization)

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise _UNAUTHORIZED

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub:
        raise _UNAUTHORIZED

    user = await auth_service.get_user_by_id(db, sub)
    if user is None:
        raise _UNAUTHORIZED
    if user.role != "contributor":
        raise _FORBIDDEN_CONTRIBUTOR
    return user

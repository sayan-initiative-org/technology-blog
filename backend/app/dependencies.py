from __future__ import annotations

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
    return user


async def require_admin(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """
    Authorize an admin caller. Accepts either:
      1. A JWT issued by /auth/login whose user has role == "admin".
      2. The legacy static `ADMIN_TOKEN` (transition shim — kept so existing
         tooling and the frontend's localStorage token continue to work
         until everyone has migrated to user accounts).

    Returns the User on JWT auth, or None when the legacy static token was
    accepted (no user record exists for it).
    """
    token = _extract_bearer(authorization)

    # Legacy ADMIN_TOKEN fallback — remove once all clients have switched to
    # JWT-issued tokens.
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
    if user.role != "admin":
        raise _FORBIDDEN
    return user

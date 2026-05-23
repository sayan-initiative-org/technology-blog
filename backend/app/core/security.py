from __future__ import annotations

import base64
import hashlib
import random
import string
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from fastapi import Header, HTTPException, status
from jose import JWTError, jwt

from app.core.config import settings

# ── Password hashing ──────────────────────────────────────────────────────────
# bcrypt's input is capped at 72 bytes. We SHA-256 prehash and base64-encode
# (60 bytes, well under 72) to lift that limit while keeping bcrypt's KDF.
# passlib is avoided because passlib 1.7.4 is incompatible with bcrypt >= 4.1.


def _prepare(password: str) -> bytes:
    digest = hashlib.sha256(password.encode("utf-8")).digest()
    return base64.b64encode(digest)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_prepare(password), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(_prepare(password), password_hash.encode("ascii"))
    except ValueError:
        return False


# ── Temp password generation ──────────────────────────────────────────────────
# Uppercase + digits only; O/0/I/1 removed to avoid transcription errors.
_TEMP_ALPHABET = (string.ascii_uppercase + string.digits).translate(
    str.maketrans("", "", "O0I1")
)


def generate_temp_password() -> str:
    return "".join(random.SystemRandom().choices(_TEMP_ALPHABET, k=8))


# ── JWT issue / verify ────────────────────────────────────────────────────────
def create_access_token(
    *, user_id: str, role: str, must_change_password: bool = False, token_version: int = 0
) -> str:
    """Issue a signed JWT for the given user. Expiry is configured via settings."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.jwt_expires_minutes)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "mcp": must_change_password,
        # TOKEN_VERSION: tv claim enables session invalidation on password change.
        # Remove tv param + claim when migrating to an IDP (e.g. Auth0, Cognito).
        "tv": token_version,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode/verify a JWT. Raises JWTError on bad signature or expiry."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


# ── Legacy static-token verifier ─────────────────────────────────────────────
# Retained so callers that still depend on the static ADMIN_TOKEN continue to
# work. New code should use `dependencies.require_admin` instead, which accepts
# JWT-issued tokens and falls back to this static token as a transition shim.
async def verify_admin_token(authorization: str = Header(...)) -> str:
    """
    Extracts and validates the Bearer token from the Authorization header.
    Returns the token string if valid, raises 401 otherwise.
    """
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthorized", "message": "Bearer token required"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    if token != settings.admin_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "unauthorized", "message": "Invalid admin token"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token


__all__ = [
    "hash_password",
    "verify_password",
    "create_access_token",
    "decode_access_token",
    "verify_admin_token",
    "generate_temp_password",
    "JWTError",
]

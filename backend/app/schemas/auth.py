from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator


class SignupRequest(BaseModel):
    name: Annotated[
        str,
        StringConstraints(min_length=1, max_length=120, strip_whitespace=True),
    ]
    email: EmailStr
    password: Annotated[str, Field(min_length=8, max_length=200)]


class LoginRequest(BaseModel):
    email: EmailStr
    password: Annotated[str, Field(min_length=1, max_length=200)]


class UserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    role: Literal["admin", "user", "super_admin", "contributor"]


class AuthResponse(BaseModel):
    """Response for /signup and /login — matches the frontend contract."""

    token: str
    user: UserSchema
    must_change_password: bool = False


class LogoutResponse(BaseModel):
    success: bool = True


class ChangePasswordRequest(BaseModel):
    """First-login forced password change (no current_password needed — token proves identity)."""
    new_password: Annotated[str, Field(min_length=8, max_length=200)]

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        errors = []
        if not re.search(r"[A-Z]", v):
            errors.append("at least one uppercase letter")
        if not re.search(r"\d", v):
            errors.append("at least one digit")
        if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", v):
            errors.append("at least one special character")
        if errors:
            raise ValueError("Password must contain " + ", ".join(errors))
        return v


class UpdatePasswordRequest(BaseModel):
    """Voluntary password change for a logged-in contributor (requires current_password)."""
    current_password: Annotated[str, Field(min_length=1, max_length=200)]
    new_password: Annotated[str, Field(min_length=8, max_length=200)]

    @field_validator("new_password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        errors = []
        if not re.search(r"[A-Z]", v):
            errors.append("at least one uppercase letter")
        if not re.search(r"\d", v):
            errors.append("at least one digit")
        if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", v):
            errors.append("at least one special character")
        if errors:
            raise ValueError("Password must contain " + ", ".join(errors))
        return v


# Kept for backwards compatibility with code that imported TokenResponse.
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

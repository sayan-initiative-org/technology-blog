from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints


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
    role: Literal["admin", "user"]


class AuthResponse(BaseModel):
    """Response for /signup and /login — matches the frontend contract."""

    token: str
    user: UserSchema


class LogoutResponse(BaseModel):
    success: bool = True


# Kept for backwards compatibility with code that imported TokenResponse.
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

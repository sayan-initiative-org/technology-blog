from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    LogoutResponse,
    SignupRequest,
    UserSchema,
)
from app.services import auth_service
from app.services.exceptions import ConflictError, ValidationError

router = APIRouter(tags=["auth"])


def _to_auth_response(user: User, token: str) -> AuthResponse:
    return AuthResponse(token=token, user=UserSchema.model_validate(user))


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
    description=(
        "Creates a new user, hashes the password with bcrypt, and returns a JWT. "
        "The very first user to sign up is auto-promoted to role='admin' "
        "(bootstrap administrator); every subsequent signup is role='user'. "
        "Returns 409 if the email is already registered."
    ),
    responses={
        201: {"description": "Account created, token issued"},
        409: {"description": "Email already registered"},
        422: {"description": "Validation error"},
    },
)
async def signup(
    payload: SignupRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    try:
        user, token = await auth_service.signup(
            db,
            name=payload.name,
            email=payload.email,
            password=payload.password,
        )
    except ConflictError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "email_exists", "message": "Email already registered"},
        )
    return _to_auth_response(user, token)


@router.post(
    "/login",
    response_model=AuthResponse,
    summary="Log in with email and password",
    description=(
        "Verifies credentials and returns a JWT. "
        "Returns 401 with a generic message on bad credentials so caller cannot "
        "distinguish unknown email from wrong password."
    ),
    responses={
        200: {"description": "Login succeeded, token issued"},
        401: {"description": "Invalid email or password"},
    },
)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> AuthResponse:
    try:
        user, token = await auth_service.login(
            db, email=payload.email, password=payload.password
        )
    except ValidationError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_credentials", "message": "Invalid email or password"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _to_auth_response(user, token)


@router.get(
    "/me",
    response_model=UserSchema,
    summary="Return the currently authenticated user",
    description="Decodes the bearer JWT and returns the user record. Returns 401 if the token is missing, malformed, or expired.",
    responses={
        200: {"description": "Current user"},
        401: {"description": "Invalid or missing token"},
    },
)
async def me(current: User = Depends(get_current_user)) -> UserSchema:
    return UserSchema.model_validate(current)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Log out the current session",
    description=(
        "Stateless JWT logout: the server has no session store to invalidate, "
        "so the client should discard its token. We still validate the token "
        "here to reject malformed requests with 401."
    ),
    responses={
        200: {"description": "Logout acknowledged"},
        401: {"description": "Invalid or missing token"},
    },
)
async def logout(_current: User = Depends(get_current_user)) -> LogoutResponse:
    # Stateless JWT — nothing to invalidate server-side. If/when token
    # revocation is needed, add a denylist check here.
    return LogoutResponse(success=True)

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rate_limit import limiter
from app.dependencies import get_current_user, require_admin_jwt, require_contributor, require_contributor_or_change_password
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    LogoutResponse,
    SignupRequest,
    UpdatePasswordRequest,
    UserSchema,
)
from app.services import auth_service
from app.services.exceptions import ConflictError, ValidationError

router = APIRouter(tags=["auth"])


def _to_auth_response(user: User, token: str) -> AuthResponse:
    return AuthResponse(
        token=token,
        user=UserSchema.model_validate(user),
        must_change_password=user.must_change_password,
    )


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
    return LogoutResponse(success=True)


@router.post(
    "/update-password",
    response_model=AuthResponse,
    summary="Voluntary password change for admin/super_admin",
    description=(
        "Verifies the caller's current password before setting a new one. "
        "Increments token_version so all other active sessions are invalidated. "
        "Issues a fresh JWT. Requires role admin or super_admin."
    ),
    responses={
        200: {"description": "Password updated, new token issued"},
        400: {"description": "Wrong current password or same password submitted"},
        401: {"description": "Invalid, missing, or stale token"},
        403: {"description": "Role not admin or super_admin"},
        429: {"description": "Rate limit exceeded (5 attempts per 15 min)"},
    },
)
@limiter.limit("5/15minute")
async def update_password(
    request: Request,
    payload: UpdatePasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_jwt),
) -> AuthResponse:
    try:
        user, token = await auth_service.update_admin_password(
            db,
            user=current_user,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )
    except ValidationError as exc:
        code = "same_password" if "differ" in str(exc) else "wrong_password"
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": code, "message": str(exc)},
        )
    return _to_auth_response(user, token)


@router.post(
    "/contributor/change-password",
    response_model=AuthResponse,
    summary="Contributor first-login password change",
    description=(
        "Validates the contributor's current (temporary) token, replaces the "
        "password with the new one, clears must_change_password, and issues a "
        "fresh JWT. Allowed even when mcp=True in the current token."
    ),
    responses={
        200: {"description": "Password changed, new token issued"},
        400: {"description": "New password is the same as current"},
        401: {"description": "Invalid or missing token"},
        403: {"description": "Not a contributor account"},
    },
)
async def contributor_change_password(
    payload: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor_or_change_password),
) -> AuthResponse:
    try:
        user, token = await auth_service.change_contributor_password(
            db, user=current_user, new_password=payload.new_password
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "same_password", "message": str(exc)},
        )
    return _to_auth_response(user, token)


@router.post(
    "/contributor/update-password",
    response_model=AuthResponse,
    summary="Voluntary password change for a logged-in contributor",
    description=(
        "Verifies the contributor's current password before setting the new one. "
        "Issues a fresh JWT. Requires full contributor auth (must_change_password=False)."
    ),
    responses={
        200: {"description": "Password updated, new token issued"},
        400: {"description": "Current password wrong or new password same as current"},
        401: {"description": "Invalid or missing token"},
        403: {"description": "Not a contributor account"},
    },
)
async def contributor_update_password(
    payload: UpdatePasswordRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor_or_change_password),
) -> AuthResponse:
    try:
        user, token = await auth_service.update_contributor_password(
            db,
            user=current_user,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "password_error", "message": str(exc)},
        )
    return _to_auth_response(user, token)

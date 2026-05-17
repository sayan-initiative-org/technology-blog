from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status

logger = logging.getLogger(__name__)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.dao import user_dao
from app.dependencies import require_super_admin
from app.models.user import User
from app.schemas.user import UpdateUserRoleRequest, UserAdminSchema, UserListResponse

router = APIRouter(tags=["admin-users"])


@router.get(
    "/users",
    response_model=UserListResponse,
    summary="List all users (super-admin)",
    dependencies=[Depends(require_super_admin)],
)
async def list_users(
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = list(result.scalars().all())
    return UserListResponse(
        users=[UserAdminSchema.model_validate(u) for u in users],
        total=len(users),
    )


@router.get(
    "/users/{user_id}",
    response_model=UserAdminSchema,
    summary="Get a single user (super-admin)",
    dependencies=[Depends(require_super_admin)],
)
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
) -> UserAdminSchema:
    user = await user_dao.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "User not found"},
        )
    return UserAdminSchema.model_validate(user)


@router.patch(
    "/users/{user_id}/role",
    response_model=UserAdminSchema,
    summary="Update a user's role (super-admin)",
    dependencies=[Depends(require_super_admin)],
)
async def update_user_role(
    user_id: str,
    payload: UpdateUserRoleRequest,
    caller: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
) -> UserAdminSchema:
    if caller.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "self_role_change", "message": "Cannot change your own role"},
        )
    user = await user_dao.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "User not found"},
        )
    updated = await user_dao.update_role(db, user, payload.role)
    await db.commit()
    await db.refresh(updated)
    logger.info("User role updated: user_id=%s new_role=%s by=%s", user_id, payload.role, caller.id)
    return UserAdminSchema.model_validate(updated)


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Hard-delete a user (super-admin)",
    description="Permanently removes the user record. Cannot delete your own account.",
    dependencies=[Depends(require_super_admin)],
)
async def delete_user(
    user_id: str,
    caller: User = Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
) -> None:
    if caller.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "self_delete", "message": "Cannot delete your own account"},
        )
    user = await user_dao.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "User not found"},
        )
    await db.delete(user)
    await db.commit()
    logger.info("User hard-deleted: user_id=%s by=%s", user_id, caller.id)

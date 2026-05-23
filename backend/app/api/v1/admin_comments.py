from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status

logger = logging.getLogger(__name__)
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.dependencies import require_admin
from app.schemas.comment import CommentAdminSchema, CommentReplySchema
from app.services import comment_service
from app.services.exceptions import CommentNotFound, InvalidStatus
from app.services.mappers import to_admin_comment_schema

router = APIRouter(tags=["admin"])


@router.get(
    "/comments",
    response_model=list[CommentAdminSchema],
    summary="List all comments (admin)",
    description=(
        "Returns all comments with optional status filter. "
        "Pending comments (oldest-first) appear before all others."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_list_comments(
    status_filter: str | None = Query(default=None, alias="status"),
    db: AsyncSession = Depends(get_db),
) -> list[CommentAdminSchema]:
    try:
        return await comment_service.admin_list(db, status_filter)
    except InvalidStatus as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_status", "message": str(exc)},
        )


@router.get(
    "/comments/pending-count",
    response_model=dict,
    summary="Count of pending comments (admin)",
    description="Returns the total number of comments awaiting moderation.",
    dependencies=[Depends(require_admin)],
)
async def admin_pending_count(db: AsyncSession = Depends(get_db)) -> dict:  # type: ignore[type-arg]
    count = await comment_service.admin_pending_count(db)
    return {"count": count}


async def _do_approve_comment(comment_id: str, db: AsyncSession) -> CommentAdminSchema:
    try:
        comment = await comment_service.admin_approve(db, comment_id)
    except CommentNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Comment not found"},
        )
    logger.info("Comment approved: comment_id=%s", comment_id)
    return to_admin_comment_schema(comment)


async def _do_hide_comment(comment_id: str, db: AsyncSession) -> CommentAdminSchema:
    try:
        comment = await comment_service.admin_hide(db, comment_id)
    except CommentNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Comment not found"},
        )
    logger.info("Comment hidden: comment_id=%s", comment_id)
    return to_admin_comment_schema(comment)


@router.patch(
    "/comments/{comment_id}/approve",
    response_model=CommentAdminSchema,
    summary="Approve a comment (admin)",
    description="Sets comment status to approved and writes an audit log entry.",
    dependencies=[Depends(require_admin)],
)
async def admin_approve_comment_patch(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentAdminSchema:
    return await _do_approve_comment(comment_id, db)


@router.post(
    "/comments/{comment_id}/approve",
    response_model=CommentAdminSchema,
    summary="Approve a comment (admin, POST alias)",
    description="Sets comment status to approved and writes an audit log entry.",
    dependencies=[Depends(require_admin)],
)
async def admin_approve_comment_post(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentAdminSchema:
    return await _do_approve_comment(comment_id, db)


@router.patch(
    "/comments/{comment_id}/hide",
    response_model=CommentAdminSchema,
    summary="Hide a comment (admin)",
    description="Sets comment status to hidden and writes an audit log entry.",
    dependencies=[Depends(require_admin)],
)
async def admin_hide_comment_patch(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentAdminSchema:
    return await _do_hide_comment(comment_id, db)


@router.post(
    "/comments/{comment_id}/hide",
    response_model=CommentAdminSchema,
    summary="Hide a comment (admin, POST alias)",
    description="Sets comment status to hidden and writes an audit log entry.",
    dependencies=[Depends(require_admin)],
)
async def admin_hide_comment_post(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentAdminSchema:
    return await _do_hide_comment(comment_id, db)


@router.delete(
    "/comments/{comment_id}",
    response_model=CommentAdminSchema,
    summary="Soft-delete a comment (admin)",
    description=(
        "Replaces the comment body with '[comment removed]' and sets status to deleted. "
        "This action is irreversible. Writes an audit log entry."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_delete_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
) -> CommentAdminSchema:
    try:
        comment = await comment_service.admin_delete(db, comment_id)
    except CommentNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Comment not found"},
        )
    logger.info("Comment deleted: comment_id=%s", comment_id)
    return to_admin_comment_schema(comment)


@router.post(
    "/comments/{comment_id}/reply",
    response_model=CommentAdminSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Post an author reply to a comment (admin)",
    description=(
        "Creates a reply with is_author=True and status=approved, bypassing moderation. "
        "No audit log is written — this is an author action, not a moderation action."
    ),
    dependencies=[Depends(require_admin)],
)
async def admin_reply_comment(
    comment_id: str,
    payload: CommentReplySchema,
    db: AsyncSession = Depends(get_db),
) -> CommentAdminSchema:
    try:
        reply = await comment_service.admin_reply(db, comment_id, payload.body)
    except CommentNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Parent comment not found"},
        )
    return to_admin_comment_schema(reply)

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dao import comment_dao
from app.models.article import Article
from app.models.comment import Comment, CommentAuditLog
from app.schemas.comment import CommentAdminSchema, CommentSchema
from app.services.exceptions import ArticleNotFound, CommentNotFound, InvalidStatus
from app.services.mappers import build_comment_tree, to_admin_comment_schema

_VALID_STATUSES = {"pending", "approved", "hidden", "deleted", "all"}


async def _verify_article_published(db: AsyncSession, article_id: str) -> None:
    result = await db.execute(
        select(Article.id).where(Article.id == article_id, Article.status == "published")
    )
    if result.scalar_one_or_none() is None:
        raise ArticleNotFound(article_id)


async def get_tree(db: AsyncSession, article_id: str) -> list[CommentSchema]:
    await _verify_article_published(db, article_id)
    comments = await comment_dao.get_approved_by_article(db, article_id)
    return build_comment_tree(comments)


async def submit(
    db: AsyncSession,
    article_id: str,
    author_name_clean: str,
    body_clean: str,
    email: str | None,
) -> None:
    await _verify_article_published(db, article_id)
    comment = Comment(
        article_id=article_id,
        parent_id=None,
        is_author=False,  # NEVER accepted from public request body — set server-side
        author_name=author_name_clean,
        email=email,
        body=body_clean,
        status="pending",
    )
    await comment_dao.save(db, comment)


async def admin_list(
    db: AsyncSession, status_filter: str | None
) -> list[CommentAdminSchema]:
    if status_filter and status_filter not in _VALID_STATUSES:
        raise InvalidStatus(
            f"status must be one of: {', '.join(sorted(_VALID_STATUSES))}"
        )
    comments = await comment_dao.get_all(db, status_filter)
    return [to_admin_comment_schema(c) for c in comments]


async def admin_pending_count(db: AsyncSession) -> int:
    return await comment_dao.count_pending(db)


async def _get_comment_or_raise(db: AsyncSession, comment_id: str) -> Comment:
    comment = await comment_dao.get_by_id(db, comment_id)
    if comment is None:
        raise CommentNotFound(comment_id)
    return comment


async def _write_audit_log(
    db: AsyncSession,
    comment_id: str,
    action: str,
    previous_status: str,
    new_status: str,
) -> None:
    log = CommentAuditLog(
        comment_id=comment_id,
        action=action,
        performed_by="admin",
        previous_status=previous_status,
        new_status=new_status,
    )
    await comment_dao.save_audit_log(db, log)


async def admin_approve(db: AsyncSession, comment_id: str) -> Comment:
    comment = await _get_comment_or_raise(db, comment_id)
    previous = comment.status
    comment.status = "approved"
    await _write_audit_log(db, comment_id, "approve", previous, "approved")
    await db.flush()
    return comment


async def admin_hide(db: AsyncSession, comment_id: str) -> Comment:
    comment = await _get_comment_or_raise(db, comment_id)
    previous = comment.status
    comment.status = "hidden"
    await _write_audit_log(db, comment_id, "hide", previous, "hidden")
    await db.flush()
    return comment


async def admin_delete(db: AsyncSession, comment_id: str) -> Comment:
    comment = await _get_comment_or_raise(db, comment_id)
    previous = comment.status
    comment.body = "[comment removed]"
    comment.status = "deleted"
    await _write_audit_log(db, comment_id, "delete", previous, "deleted")
    await db.flush()
    return comment


async def admin_reply(db: AsyncSession, comment_id: str, body: str) -> Comment:
    parent = await _get_comment_or_raise(db, comment_id)
    reply = Comment(
        article_id=parent.article_id,
        parent_id=comment_id,
        is_author=True,  # Set server-side — never from public request body
        author_name="Author",
        email=None,
        body=body,
        status="approved",  # Author replies bypass moderation
    )
    await comment_dao.save(db, reply)
    # No audit log — this is an author action per ADR
    return reply

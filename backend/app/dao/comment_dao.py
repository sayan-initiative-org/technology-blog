from __future__ import annotations

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.comment import Comment, CommentAuditLog


async def get_approved_by_article(db: AsyncSession, article_id: str) -> list[Comment]:
    result = await db.execute(
        select(Comment)
        .where(
            Comment.article_id == article_id,
            Comment.status == "approved",
        )
        .order_by(Comment.created_at.asc())
    )
    return list(result.scalars().all())


async def get_by_id(db: AsyncSession, comment_id: str) -> Comment | None:
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    return result.scalar_one_or_none()


async def get_all(db: AsyncSession, status_filter: str | None) -> list[Comment]:
    query = select(Comment)
    if status_filter and status_filter != "all":
        query = query.where(Comment.status == status_filter)
    # Pending first (oldest), then the rest ordered by created_at desc
    query = query.order_by(
        case((Comment.status == "pending", 0), else_=1),
        Comment.created_at.asc(),
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def count_pending(db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count(Comment.id)).where(Comment.status == "pending")
    )
    return result.scalar_one() or 0


async def save(db: AsyncSession, comment: Comment) -> None:
    db.add(comment)
    await db.flush()


async def save_audit_log(db: AsyncSession, log: CommentAuditLog) -> None:
    db.add(log)
    await db.flush()

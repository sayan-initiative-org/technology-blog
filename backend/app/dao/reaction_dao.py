from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.reaction import Reaction


async def get_by_article_and_session(
    db: AsyncSession, article_id: str, session_token: str
) -> Reaction | None:
    result = await db.execute(
        select(Reaction).where(
            Reaction.article_id == article_id,
            Reaction.session_token == session_token,
        )
    )
    return result.scalar_one_or_none()


async def get_counts_by_article(db: AsyncSession, article_id: str) -> dict[str, int]:
    counts_result = await db.execute(
        select(Reaction.emoji, func.count(Reaction.id))
        .where(Reaction.article_id == article_id)
        .group_by(Reaction.emoji)
    )
    return {row[0]: row[1] for row in counts_result.all()}


async def get_user_reaction(
    db: AsyncSession, article_id: str, session_token: str
) -> str | None:
    result = await db.execute(
        select(Reaction.emoji).where(
            Reaction.article_id == article_id,
            Reaction.session_token == session_token,
        )
    )
    return result.scalar_one_or_none()


async def delete(db: AsyncSession, reaction: Reaction) -> None:
    await db.delete(reaction)


async def save(db: AsyncSession, reaction: Reaction) -> None:
    db.add(reaction)
    await db.flush()


async def count_by_article(db: AsyncSession, article_id: str) -> int:
    result = await db.execute(
        select(func.count(Reaction.id)).where(Reaction.article_id == article_id)
    )
    return result.scalar_one() or 0

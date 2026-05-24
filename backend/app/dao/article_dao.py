from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import NamedTuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.article import Article, Quarter
from app.models.reaction import Reaction
from app.models.user import User


async def get_published_by_slug(db: AsyncSession, slug: str) -> Article | None:
    result = await db.execute(
        select(Article)
        .where(Article.slug == slug, Article.status == "published", Article.deleted_at.is_(None))
        .options(selectinload(Article.quarter))
    )
    return result.scalar_one_or_none()


async def get_by_id(db: AsyncSession, article_id: str) -> Article | None:
    result = await db.execute(
        select(Article)
        .where(Article.id == article_id, Article.deleted_at.is_(None))
        .options(selectinload(Article.quarter))
    )
    return result.scalar_one_or_none()


async def get_by_ids(db: AsyncSession, ids: list[str]) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.id.in_(ids), Article.status == "published", Article.deleted_at.is_(None))
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_published_ordered_by_date(db: AsyncSession, limit: int) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published", Article.deleted_at.is_(None))
        .order_by(Article.published_at.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_published_ordered_by_reactions(db: AsyncSession, limit: int) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published", Article.deleted_at.is_(None))
        .order_by(Article.reaction_count.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_published_ordered_by_windowed_reactions(
    db: AsyncSession, threshold: int, window_days: int, limit: int
) -> list[Article]:
    cutoff = datetime.now(tz=timezone.utc) - timedelta(days=window_days)
    windowed_count = (
        select(Reaction.article_id, func.count(Reaction.id).label("wcount"))
        .where(Reaction.created_at >= cutoff)
        .group_by(Reaction.article_id)
        .having(func.count(Reaction.id) >= threshold)
        .subquery()
    )
    result = await db.execute(
        select(Article)
        .join(windowed_count, Article.id == windowed_count.c.article_id)
        .where(Article.status == "published", Article.deleted_at.is_(None))
        .order_by(windowed_count.c.wcount.desc(), Article.published_at.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_curated(db: AsyncSession, limit: int) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published", Article.is_curated_pick == True, Article.deleted_at.is_(None))  # noqa: E712
        .order_by(Article.published_at.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_all_published(db: AsyncSession) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published", Article.deleted_at.is_(None))
        .order_by(Article.published_at.desc())
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_all_by_status(db: AsyncSession, status_filter: str | None) -> list[Article]:
    q = select(Article).options(selectinload(Article.quarter))
    q = q.where(Article.deleted_at.is_(None))
    if status_filter in ("draft", "published"):
        q = q.where(Article.status == status_filter)
    q = q.order_by(Article.created_at.desc())
    result = await db.execute(q)
    return list(result.scalars().all())


async def get_or_create_quarter(
    db: AsyncSession,
    year: int,
    quarter_number: int,
    theme_title: str | None = None,
) -> Quarter:
    result = await db.execute(
        select(Quarter).where(
            Quarter.year == year,
            Quarter.quarter_number == quarter_number,
        )
    )
    quarter = result.scalar_one_or_none()
    if quarter is None:
        quarter = Quarter(year=year, quarter_number=quarter_number, theme_title=theme_title)
        db.add(quarter)
        await db.flush()
    elif theme_title is not None:
        quarter.theme_title = theme_title
        await db.flush()
    return quarter


async def save(db: AsyncSession, article: Article) -> None:
    db.add(article)
    await db.flush()


async def check_slug_exists(db: AsyncSession, slug: str) -> bool:
    result = await db.execute(
        select(Article.id).where(Article.slug == slug)
    )
    return result.scalar_one_or_none() is not None


async def soft_delete(db: AsyncSession, article: Article) -> None:
    article.deleted_at = datetime.now(tz=timezone.utc)
    await db.flush()


async def restore(db: AsyncSession, article: Article) -> None:
    article.deleted_at = None
    await db.flush()


async def hard_delete(db: AsyncSession, article: Article) -> None:
    await db.delete(article)
    await db.flush()


async def get_any_by_id(db: AsyncSession, article_id: str) -> Article | None:
    result = await db.execute(
        select(Article)
        .where(Article.id == article_id)
        .options(selectinload(Article.quarter))
    )
    return result.scalar_one_or_none()


async def get_deleted_by_status(db: AsyncSession, status_filter: str | None) -> list[Article]:
    q = select(Article).options(selectinload(Article.quarter))
    q = q.where(Article.deleted_at.isnot(None))
    if status_filter in ("draft", "published"):
        q = q.where(Article.status == status_filter)
    q = q.order_by(Article.deleted_at.desc())
    result = await db.execute(q)
    return list(result.scalars().all())


# ── Contributor-scoped queries ─────────────────────────────────────────────────

async def get_contributor_articles(db: AsyncSession, author_id: str) -> list[Article]:
    """All non-deleted articles owned by this contributor."""
    result = await db.execute(
        select(Article)
        .where(Article.author_id == author_id, Article.deleted_at.is_(None))
        .order_by(Article.updated_at.desc())
    )
    return list(result.scalars().all())


async def get_contributor_article(
    db: AsyncSession, article_id: str, author_id: str
) -> Article | None:
    """Single article scoped to its contributor owner."""
    result = await db.execute(
        select(Article).where(
            Article.id == article_id,
            Article.author_id == author_id,
            Article.deleted_at.is_(None),
        )
    )
    return result.scalar_one_or_none()


async def count_active_submissions(db: AsyncSession, author_id: str) -> int:
    """Count articles in submitted or revisions_requested state for a contributor."""
    result = await db.execute(
        select(func.count())
        .select_from(Article)
        .where(
            Article.author_id == author_id,
            Article.status.in_(["submitted", "revisions_requested"]),
            Article.deleted_at.is_(None),
        )
    )
    return int(result.scalar_one())


class SubmittedArticleRow(NamedTuple):
    article: Article
    author_name: str | None


async def get_submitted_articles(db: AsyncSession) -> list[SubmittedArticleRow]:
    """All articles in submitted state with contributor name, for super-admin review queue."""
    result = await db.execute(
        select(Article, User.name)
        .outerjoin(User, Article.author_id == User.id)
        .where(Article.status == "submitted", Article.deleted_at.is_(None))
        .order_by(Article.updated_at.asc())
    )
    return [SubmittedArticleRow(article=row[0], author_name=row[1]) for row in result.all()]

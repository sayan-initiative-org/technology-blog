from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.article import Article, Quarter


async def get_published_by_slug(db: AsyncSession, slug: str) -> Article | None:
    result = await db.execute(
        select(Article)
        .where(Article.slug == slug, Article.status == "published")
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
        .where(Article.id.in_(ids), Article.status == "published")
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_published_ordered_by_date(db: AsyncSession, limit: int) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published")
        .order_by(Article.published_at.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_published_ordered_by_reactions(db: AsyncSession, limit: int) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published")
        .order_by(Article.reaction_count.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_curated(db: AsyncSession, limit: int) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published", Article.is_curated_pick == True)  # noqa: E712
        .order_by(Article.published_at.desc())
        .limit(limit)
        .options(selectinload(Article.quarter))
    )
    return list(result.scalars().all())


async def get_all_published(db: AsyncSession) -> list[Article]:
    result = await db.execute(
        select(Article)
        .where(Article.status == "published")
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

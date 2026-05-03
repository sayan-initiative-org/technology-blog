from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.search import ArticleIndexDoc, MeilisearchClient
from app.dao import article_dao
from app.models.article import Article, Quarter
from app.schemas.article import (
    ArchiveQuarterGroup,
    ArchiveResponse,
    ArticleAdminResponse,
    ArticleCardSchema,
    ArticleResponse,
    ArticleUpdateSchema,
    HomePageResponse,
    QuarterSchema,
)
from app.services.exceptions import ArticleNotFound, ConflictError, ValidationError
from app.services.mappers import to_admin_response, to_card


def _quarter_number_from_month(month: int) -> int:
    """Map calendar month to quarter number 1–4."""
    return (month - 1) // 3 + 1


async def get_article_page(
    db: AsyncSession, slug: str
) -> tuple[Article, list[ArticleCardSchema]]:
    article = await article_dao.get_published_by_slug(db, slug)
    if article is None:
        raise ArticleNotFound(slug)

    try:
        related_ids: list[str] = json.loads(article.related_ids or "[]")
    except (json.JSONDecodeError, ValueError):
        related_ids = []

    related_articles: list[ArticleCardSchema] = []
    if related_ids:
        related = await article_dao.get_by_ids(db, related_ids)
        related_articles = [to_card(a) for a in related]

    return article, related_articles


async def get_home_sections(db: AsyncSession) -> HomePageResponse:
    latest = await article_dao.get_published_ordered_by_date(db, limit=5)
    popular = await article_dao.get_published_ordered_by_reactions(db, limit=5)
    curated = await article_dao.get_curated(db, limit=5)

    return HomePageResponse(
        latest=[to_card(a) for a in latest],
        most_popular=[to_card(a) for a in popular],
        curated_picks=[to_card(a) for a in curated],
    )


async def get_archive(db: AsyncSession) -> ArchiveResponse:
    articles = await article_dao.get_all_published(db)

    quarter_map: dict[str, tuple[Quarter, list[ArticleCardSchema]]] = {}
    for article in articles:
        if article.quarter is None:
            continue
        qid = article.quarter.id
        if qid not in quarter_map:
            quarter_map[qid] = (article.quarter, [])
        quarter_map[qid][1].append(to_card(article))

    sorted_quarters = sorted(
        quarter_map.values(),
        key=lambda pair: (pair[0].year, pair[0].quarter_number),
        reverse=True,
    )

    groups = [
        ArchiveQuarterGroup(
            quarter=QuarterSchema.model_validate(q),
            articles=cards,
        )
        for q, cards in sorted_quarters
    ]

    return ArchiveResponse(quarters=groups)


async def admin_get(db: AsyncSession, article_id: str) -> Article:
    article = await article_dao.get_by_id(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)
    return article


async def admin_update(
    db: AsyncSession, article_id: str, payload: ArticleUpdateSchema
) -> Article:
    article = await article_dao.get_by_id(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)

    # Last-write guard
    if payload.updated_at is not None:
        payload_ts = payload.updated_at
        article_ts = article.updated_at
        if payload_ts.tzinfo is None:
            payload_ts = payload_ts.replace(tzinfo=timezone.utc)
        if article_ts.tzinfo is None:
            article_ts = article_ts.replace(tzinfo=timezone.utc)
        if payload_ts < article_ts:
            raise ConflictError("Content was updated elsewhere")

    if payload.title is not None:
        article.title = payload.title
    if payload.summary is not None:
        article.summary = payload.summary
    if payload.body_json is not None:
        article.body_json = payload.body_json
    if payload.tags is not None:
        article.tags = payload.tags
    if payload.related_ids is not None:
        article.related_ids = payload.related_ids
    if payload.is_curated_pick is not None:
        article.is_curated_pick = payload.is_curated_pick

    if payload.quarter_theme_title is not None:
        now = datetime.now(tz=timezone.utc)
        year = now.year
        qnum = _quarter_number_from_month(now.month)
        quarter = await article_dao.get_or_create_quarter(
            db, year, qnum, theme_title=payload.quarter_theme_title
        )
        article.quarter_id = quarter.id

    await db.flush()
    await db.refresh(article)
    await db.refresh(article, ["quarter"])

    return article


async def admin_publish(db: AsyncSession, article_id: str) -> Article:
    article = await article_dao.get_by_id(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)

    if not article.title or not article.summary:
        raise ValidationError("title and summary are required before publishing")

    now_utc = datetime.now(tz=timezone.utc)
    article.status = "published"
    article.published_at = now_utc

    if article.quarter_id is None:
        year = now_utc.year
        qnum = _quarter_number_from_month(now_utc.month)
        quarter = await article_dao.get_or_create_quarter(db, year, qnum)
        article.quarter_id = quarter.id

    await db.flush()
    await db.refresh(article, ["quarter"])

    return article


async def admin_create_empty(db: AsyncSession) -> Article:
    from app.services.upload_service import _ensure_unique_slug, _slugify

    base_slug = _slugify("untitled")
    slug = await _ensure_unique_slug(db, base_slug)
    article = Article(
        slug=slug,
        title="Untitled",
        summary=None,
        body_json=None,
        status="draft",
    )
    await article_dao.save(db, article)
    await db.refresh(article, ["quarter"])
    return article


async def admin_unpublish(db: AsyncSession, article_id: str) -> Article:
    article = await article_dao.get_by_id(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)

    article.status = "draft"
    article.published_at = None
    await db.flush()
    await db.refresh(article, ["quarter"])

    return article


async def _get_including_deleted(db: AsyncSession, article_id: str) -> Article | None:
    result = await db.execute(
        select(Article)
        .where(Article.id == article_id)
        .options(selectinload(Article.quarter))
        .execution_options(populate_existing=True)
    )
    return result.scalar_one_or_none()


async def admin_soft_delete(db: AsyncSession, article_id: str) -> Article:
    article = await article_dao.get_by_id(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)

    await article_dao.soft_delete(db, article)
    refreshed = await _get_including_deleted(db, article_id)
    assert refreshed is not None
    return refreshed


async def admin_hard_delete(db: AsyncSession, article_id: str) -> str:
    article = await article_dao.get_any_by_id(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)
    if article.deleted_at is None:
        raise ValidationError("Only soft-deleted articles can be permanently deleted")
    await article_dao.hard_delete(db, article)
    return article_id


async def admin_restore(db: AsyncSession, article_id: str) -> Article:
    article = await _get_including_deleted(db, article_id)
    if article is None:
        raise ArticleNotFound(article_id)

    await article_dao.restore(db, article)
    refreshed = await _get_including_deleted(db, article_id)
    assert refreshed is not None
    return refreshed


async def _sync_to_meilisearch(client: MeilisearchClient, article: Article) -> None:
    """Background task: index article in Meilisearch."""
    try:
        doc = ArticleIndexDoc(
            id=article.id,
            title=article.title,
            summary=article.summary,
            slug=article.slug,
            published_at=article.published_at.isoformat() if article.published_at else None,
        )
        await client.index_article(doc)
    except Exception:
        pass  # Best-effort; do not surface Meilisearch errors to caller


async def _remove_from_meilisearch(client: MeilisearchClient, article_id: str) -> None:
    """Background task: remove article from Meilisearch."""
    try:
        await client.delete_article(article_id)
    except Exception:
        pass

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.article import ArchiveResponse, ArticleResponse, HomePageResponse
from app.services import article_service
from app.services.exceptions import ArticleNotFound
from app.services.mappers import reading_time, to_card

router = APIRouter(tags=["articles"])


@router.get(
    "/articles/{slug}",
    response_model=ArticleResponse,
    summary="Get a published article by slug",
    description=(
        "Returns the full article content including quarter info and related articles. "
        "Returns 404 if the article does not exist or is not published."
    ),
)
async def get_article(slug: str, db: AsyncSession = Depends(get_db)) -> ArticleResponse:
    try:
        article, related_articles = await article_service.get_article_page(db, slug)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )

    return ArticleResponse(
        id=article.id,
        slug=article.slug,
        title=article.title,
        summary=article.summary,
        body_json=article.body_json,
        status=article.status,
        reaction_count=article.reaction_count,
        tags=article.tags,
        related_ids=article.related_ids,
        is_curated_pick=article.is_curated_pick,
        published_at=article.published_at,
        created_at=article.created_at,
        updated_at=article.updated_at,
        quarter=article.quarter,
        related_articles=related_articles,
        reading_time_minutes=reading_time(article.body_json),
    )


@router.get(
    "/archive",
    response_model=ArchiveResponse,
    summary="Archive — all published articles grouped by quarter",
    description=(
        "Returns all published articles grouped by their assigned quarter. "
        "Quarters are sorted reverse-chronologically (year desc, quarter_number desc). "
        "Only quarters with at least one published article are included."
    ),
)
async def get_archive(db: AsyncSession = Depends(get_db)) -> ArchiveResponse:
    return await article_service.get_archive(db)

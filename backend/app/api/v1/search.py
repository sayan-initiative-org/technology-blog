from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rate_limit import limiter
from app.core.search import fts_search
from app.schemas.search import SearchHighlight, SearchResultSchema

router = APIRouter(tags=["search"])

_MAX_QUERY_LEN = 200


@router.get(
    "/search",
    response_model=list[SearchResultSchema],
    summary="Full-text article search via PostgreSQL",
)
@limiter.limit("30/minute")
async def search_articles(
    request: Request,
    q: str,
    db: AsyncSession = Depends(get_db),
) -> list[SearchResultSchema]:
    if len(q) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_query", "message": "Query must be at least 2 characters"},
        )

    q = q[:_MAX_QUERY_LEN]

    try:
        hits = await fts_search(db, q)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "search_unavailable", "message": "Search service is temporarily unavailable"},
        )

    results: list[SearchResultSchema] = []
    for hit in hits:
        published_at_raw = hit.get("published_at")
        published_at: datetime | None = None
        if published_at_raw:
            if isinstance(published_at_raw, datetime):
                published_at = published_at_raw
            else:
                try:
                    published_at = datetime.fromisoformat(str(published_at_raw))
                except (ValueError, TypeError):
                    published_at = None

        results.append(
            SearchResultSchema(
                id=str(hit.get("id", "")),
                title=str(hit.get("title", "")),
                summary=hit.get("summary"),
                slug=str(hit.get("slug", "")),
                published_at=published_at,
                quarter=hit.get("quarter_theme"),
                highlights=SearchHighlight(
                    title=hit.get("title_headline"),
                    summary=hit.get("summary_headline"),
                ),
            )
        )

    return results

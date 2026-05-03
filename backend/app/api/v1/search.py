from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from slowapi.errors import RateLimitExceeded

from app.api.deps import get_search_client
from app.core.rate_limit import limiter
from app.core.search import MeilisearchClient
from app.schemas.search import SearchHighlight, SearchResultSchema

router = APIRouter(tags=["search"])

_MAX_QUERY_LEN = 200


@router.get(
    "/search",
    response_model=list[SearchResultSchema],
    summary="Full-text article search via Meilisearch",
    description=(
        "Searches articles by title and summary using Meilisearch. "
        "Returns highlighted snippets in the `highlights` field. "
        "Rate-limited to 30 requests per IP per minute."
    ),
)
@limiter.limit("30/minute")
async def search_articles(
    request: Request,
    q: str,
    search_client: MeilisearchClient = Depends(get_search_client),
) -> list[SearchResultSchema]:
    if len(q) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_query", "message": "Query must be at least 2 characters"},
        )

    q = q[:_MAX_QUERY_LEN]

    try:
        hits = await search_client.search(q)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "search_unavailable", "message": "Search service is temporarily unavailable"},
        )

    results: list[SearchResultSchema] = []
    for hit in hits:
        formatted = hit.get("_formatted", {})
        published_at_raw = hit.get("published_at")
        published_at: datetime | None = None
        if published_at_raw:
            try:
                published_at = datetime.fromisoformat(published_at_raw)
            except (ValueError, TypeError):
                published_at = None

        results.append(
            SearchResultSchema(
                id=hit.get("id", 0),
                title=hit.get("title", ""),
                summary=hit.get("summary"),
                slug=hit.get("slug", ""),
                published_at=published_at,
                quarter=hit.get("quarter"),
                highlights=SearchHighlight(
                    title=formatted.get("title"),
                    summary=formatted.get("summary"),
                ),
            )
        )

    return results

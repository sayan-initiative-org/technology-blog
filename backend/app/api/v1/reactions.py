from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.reaction import ReactionCountsSchema, ReactionSubmitSchema
from app.services import reaction_service
from app.services.exceptions import ArticleNotFound

router = APIRouter(tags=["reactions"])


@router.get(
    "/articles/{article_id}/reactions",
    response_model=ReactionCountsSchema,
    summary="Get reaction counts for an article",
    description=(
        "Returns counts for like/clap/celebrate reactions and the current user's reaction "
        "based on the session_token query parameter."
    ),
)
async def get_reactions(
    article_id: str,
    session_token: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> ReactionCountsSchema:
    try:
        return await reaction_service.get_counts(db, article_id, session_token)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )


@router.post(
    "/articles/{article_id}/reactions",
    response_model=ReactionCountsSchema,
    summary="Submit or remove a reaction",
    description=(
        "Upserts a reaction for the given article and session token. "
        "Set reaction_type to null to remove the existing reaction. "
        "Rate-limited to 10 changes per session per article per hour — "
        "when exceeded, the current counts are returned silently without error."
    ),
)
async def post_reaction(
    article_id: str,
    payload: ReactionSubmitSchema,
    db: AsyncSession = Depends(get_db),
) -> ReactionCountsSchema:
    try:
        return await reaction_service.submit(db, article_id, payload)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )

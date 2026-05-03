from __future__ import annotations

import re

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.rate_limit import limiter
from app.schemas.comment import CommentSchema, CommentSubmitSchema
from app.services import comment_service
from app.services.exceptions import ArticleNotFound

router = APIRouter(tags=["comments"])

# Regex to strip HTML/script tags
_HTML_TAG_RE = re.compile(r"<[^>]+>", re.IGNORECASE)


def _strip_html(text: str) -> str:
    return _HTML_TAG_RE.sub("", text).strip()


@router.get(
    "/articles/{article_id}/comments",
    response_model=list[CommentSchema],
    summary="Get approved comments for an article",
    description=(
        "Returns only approved comments, with author replies nested under their parent. "
        "Top-level comments are ordered by created_at ascending."
    ),
)
async def get_comments(
    article_id: str,
    db: AsyncSession = Depends(get_db),
) -> list[CommentSchema]:
    try:
        return await comment_service.get_tree(db, article_id)
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )


@router.post(
    "/articles/{article_id}/comments",
    response_model=dict,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a comment for an article",
    description=(
        "Submits a new comment for moderation. Comments start with status='pending'. "
        "Rate-limited to 5 submissions per IP per article per 24 hours. "
        "HTML and script tags are stripped from author_name and body before storage. "
        "The is_author flag is always set server-side and never accepted from the request."
    ),
)
@limiter.limit("5/day", key_func=lambda request: f"{request.client.host}:{request.path_params.get('article_id')}")
async def post_comment(
    request: Request,
    article_id: str,
    payload: CommentSubmitSchema,
    db: AsyncSession = Depends(get_db),
) -> dict:  # type: ignore[type-arg]
    # Strip HTML from user-supplied content
    clean_author_name = _strip_html(payload.author_name)
    clean_body = _strip_html(payload.body)

    if not clean_author_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "invalid_input", "message": "author_name cannot be empty after sanitization"},
        )
    if not clean_body:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "invalid_input", "message": "body cannot be empty after sanitization"},
        )

    try:
        await comment_service.submit(
            db,
            article_id,
            author_name_clean=clean_author_name,
            body_clean=clean_body,
            email=payload.email,
        )
    except ArticleNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Article not found"},
        )

    return {"success": True}

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status

logger = logging.getLogger(__name__)
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.api.deps import get_db
from app.dao import article_dao
from app.dependencies import require_contributor
from app.models.article import Article
from app.models.user import User

router = APIRouter(tags=["contributor-articles"])


# ── Schemas ────────────────────────────────────────────────────────────────────

class ContributorArticleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    summary: str | None
    body_json: str | None
    status: str
    tags: str
    revision_notes: str | None
    author_id: str | None
    created_at: datetime
    updated_at: datetime


class ContributorArticleCreateRequest(BaseModel):
    title: Annotated[str, StringConstraints(min_length=1, max_length=500, strip_whitespace=True)] = "Untitled"


class ContributorArticleUpdateRequest(BaseModel):
    title: Annotated[str, StringConstraints(min_length=1, max_length=500, strip_whitespace=True)] | None = None
    summary: Annotated[str, StringConstraints(max_length=500, strip_whitespace=True)] | None = None
    body_json: str | None = None
    tags: str | None = None  # JSON array string


# ── Helpers ────────────────────────────────────────────────────────────────────

def _slugify(title: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", title.lower())
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug[:80] or "article"


async def _make_unique_slug(db: AsyncSession, base: str) -> str:
    slug = base
    suffix = 1
    while await article_dao.check_slug_exists(db, slug):
        slug = f"{base}-{suffix}"
        suffix += 1
    return slug


def _get_article_or_403(article: Article | None, user_id: str) -> Article:
    if article is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "forbidden", "message": "Article not found or not yours"},
        )
    return article


# ── Routes ─────────────────────────────────────────────────────────────────────

@router.get(
    "/contributor/articles",
    response_model=list[ContributorArticleSchema],
    summary="List contributor's own articles",
)
async def list_my_articles(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> list[ContributorArticleSchema]:
    articles = await article_dao.get_contributor_articles(db, current_user.id)
    return [ContributorArticleSchema.model_validate(a) for a in articles]


@router.post(
    "/contributor/articles",
    response_model=ContributorArticleSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new contributor draft",
)
async def create_contributor_article(
    payload: ContributorArticleCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> ContributorArticleSchema:
    base_slug = _slugify(payload.title)
    slug = await _make_unique_slug(db, base_slug)

    article = Article(
        slug=slug,
        title=payload.title,
        status="draft",
        author_id=current_user.id,
    )
    db.add(article)
    await db.flush()
    await db.refresh(article)
    await db.commit()
    logger.info("Contributor draft created: article_id=%s user_id=%s", article.id, current_user.id)
    return ContributorArticleSchema.model_validate(article)


@router.get(
    "/contributor/articles/{article_id}",
    response_model=ContributorArticleSchema,
    summary="Get a contributor's own article",
)
async def get_contributor_article(
    article_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> ContributorArticleSchema:
    article = await article_dao.get_contributor_article(db, article_id, current_user.id)
    _get_article_or_403(article, current_user.id)
    return ContributorArticleSchema.model_validate(article)


@router.patch(
    "/contributor/articles/{article_id}",
    response_model=ContributorArticleSchema,
    summary="Update a contributor draft (only allowed in draft or revisions_requested state)",
)
async def update_contributor_article(
    article_id: str,
    payload: ContributorArticleUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> ContributorArticleSchema:
    article = await article_dao.get_contributor_article(db, article_id, current_user.id)
    _get_article_or_403(article, current_user.id)

    if article.status not in ("draft", "revisions_requested"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "invalid_status_transition",
                "current_status": article.status,
            },
        )

    if payload.title is not None:
        article.title = payload.title
    if payload.summary is not None:
        article.summary = payload.summary
    if payload.body_json is not None:
        article.body_json = payload.body_json
    if payload.tags is not None:
        article.tags = payload.tags

    await article_dao.save(db, article)
    await db.commit()
    await db.refresh(article)
    return ContributorArticleSchema.model_validate(article)


@router.delete(
    "/contributor/articles/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a contributor draft (only draft state)",
)
async def delete_contributor_article(
    article_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> None:
    article = await article_dao.get_contributor_article(db, article_id, current_user.id)
    _get_article_or_403(article, current_user.id)

    if article.status != "draft":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "invalid_status_transition",
                "current_status": article.status,
            },
        )

    await article_dao.hard_delete(db, article)
    await db.commit()
    logger.info("Contributor draft deleted: article_id=%s user_id=%s", article_id, current_user.id)


@router.post(
    "/contributor/articles/{article_id}/submit",
    response_model=ContributorArticleSchema,
    summary="Submit a draft for super-admin review",
    description=(
        "Moves the article from 'draft' or 'revisions_requested' to 'submitted'. "
        "Enforces a 1-active-submission cap per contributor. "
        "Returns 409 with code='active_submission_exists' if cap is exceeded, "
        "or code='invalid_status_transition' if the article is not in a submittable state."
    ),
)
async def submit_article(
    article_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> ContributorArticleSchema:
    article = await article_dao.get_contributor_article(db, article_id, current_user.id)
    _get_article_or_403(article, current_user.id)

    if article.status not in ("draft", "revisions_requested"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "invalid_status_transition",
                "current_status": article.status,
            },
        )

    if not article.body_json or not article.body_json.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "validation_error", "message": "body_json is required before submitting"},
        )

    # 1-active-submission cap.
    # count_active_submissions counts both submitted and revisions_requested.
    # When the article is in revisions_requested it is already counted — re-submitting
    # it doesn't increase the cap count, so exclude it from the threshold check.
    active_count = await article_dao.count_active_submissions(db, current_user.id)
    # If this article itself is revisions_requested, it contributes 1 to active_count
    # and will still contribute 1 after transitioning to submitted — no net change.
    # Only block when a *different* article is the cap holder.
    cap_exceeded = (
        article.status == "draft" and active_count >= 1
    ) or (
        article.status == "revisions_requested" and active_count > 1
    )
    if cap_exceeded:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "active_submission_exists"},
        )

    article.status = "submitted"
    await article_dao.save(db, article)
    await db.commit()
    await db.refresh(article)
    logger.info("Article submitted for review: article_id=%s user_id=%s", article_id, current_user.id)
    return ContributorArticleSchema.model_validate(article)


@router.post(
    "/contributor/articles/{article_id}/withdraw",
    response_model=ContributorArticleSchema,
    summary="Withdraw a submitted article back to draft",
)
async def withdraw_article(
    article_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_contributor),
) -> ContributorArticleSchema:
    article = await article_dao.get_contributor_article(db, article_id, current_user.id)
    _get_article_or_403(article, current_user.id)

    if article.status != "submitted":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "invalid_status_transition",
                "current_status": article.status,
            },
        )

    article.status = "draft"
    await article_dao.save(db, article)
    await db.commit()
    await db.refresh(article)
    logger.info("Article withdrawn: article_id=%s user_id=%s", article_id, current_user.id)
    return ContributorArticleSchema.model_validate(article)

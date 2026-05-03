from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dao import reaction_dao
from app.models.article import Article
from app.models.reaction import Reaction
from app.schemas.reaction import ReactionCountsSchema, ReactionSubmitSchema
from app.services.exceptions import ArticleNotFound

# In-memory rate limit tracker: { (article_id, session_token): [timestamp, ...] }
# Stored per process — simple and sufficient per ADR decision.
_reaction_change_log: dict[tuple[str, str], list[datetime]] = {}
_RATE_LIMIT_MAX = 10
_RATE_LIMIT_WINDOW_SECONDS = 3600  # 1 hour


def _check_reaction_rate_limit(article_id: str, session_token: str) -> bool:
    """Return True if allowed, False if rate limit exceeded."""
    key = (article_id, session_token)
    now = datetime.now(tz=timezone.utc)
    cutoff = now.timestamp() - _RATE_LIMIT_WINDOW_SECONDS

    existing = _reaction_change_log.get(key, [])
    # Prune old entries
    existing = [ts for ts in existing if ts.timestamp() > cutoff]
    _reaction_change_log[key] = existing

    return len(existing) < _RATE_LIMIT_MAX


def _record_reaction_change(article_id: str, session_token: str) -> None:
    key = (article_id, session_token)
    now = datetime.now(tz=timezone.utc)
    if key not in _reaction_change_log:
        _reaction_change_log[key] = []
    _reaction_change_log[key].append(now)


async def _build_counts(
    db: AsyncSession,
    article_id: str,
    session_token: str | None = None,
) -> ReactionCountsSchema:
    counts = await reaction_dao.get_counts_by_article(db, article_id)

    user_reaction: str | None = None
    if session_token:
        user_reaction = await reaction_dao.get_user_reaction(db, article_id, session_token)

    like = counts.get("like", 0)
    clap = counts.get("clap", 0)
    celebrate = counts.get("celebrate", 0)

    return ReactionCountsSchema(
        article_id=article_id,
        like=like,
        clap=clap,
        celebrate=celebrate,
        total=like + clap + celebrate,
        user_reaction=user_reaction,
    )


async def _verify_article_published(db: AsyncSession, article_id: str) -> Article:
    result = await db.execute(
        select(Article).where(Article.id == article_id, Article.status == "published")
    )
    article = result.scalar_one_or_none()
    if article is None:
        raise ArticleNotFound(article_id)
    return article


async def get_counts(
    db: AsyncSession, article_id: str, session_token: str | None
) -> ReactionCountsSchema:
    # Verify article exists
    result = await db.execute(
        select(Article.id).where(Article.id == article_id, Article.status == "published")
    )
    if result.scalar_one_or_none() is None:
        raise ArticleNotFound(article_id)

    return await _build_counts(db, article_id, session_token)


async def submit(
    db: AsyncSession, article_id: str, payload: ReactionSubmitSchema
) -> ReactionCountsSchema:
    article = await _verify_article_published(db, article_id)

    # Rate-limit check — silently return counts if exceeded (US-005)
    if not _check_reaction_rate_limit(article_id, payload.session_token):
        return await _build_counts(db, article_id, payload.session_token)

    existing_reaction = await reaction_dao.get_by_article_and_session(
        db, article_id, payload.session_token
    )

    changed = False

    if payload.reaction_type is None:
        # Remove reaction
        if existing_reaction is not None:
            await reaction_dao.delete(db, existing_reaction)
            changed = True
    else:
        if existing_reaction is None:
            # Insert new
            new_reaction = Reaction(
                article_id=article_id,
                session_token=payload.session_token,
                emoji=payload.reaction_type,
            )
            await reaction_dao.save(db, new_reaction)
            changed = True
        elif existing_reaction.emoji != payload.reaction_type:
            # Update emoji
            existing_reaction.emoji = payload.reaction_type
            changed = True

    if changed:
        _record_reaction_change(article_id, payload.session_token)
        # Flush to apply changes before counting
        await db.flush()

        # Recount total reactions and update denormalized field transactionally
        new_total = await reaction_dao.count_by_article(db, article_id)
        article.reaction_count = new_total
        await db.flush()

    return await _build_counts(db, article_id, payload.session_token)

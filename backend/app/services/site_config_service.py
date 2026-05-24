from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.dao import site_config_dao
from app.dao.site_config_dao import HomepageConfig
from app.services.exceptions import ValidationError


async def get_homepage_config(db: AsyncSession) -> HomepageConfig:
    return await site_config_dao.get_homepage_config(db)


async def update_homepage_config(
    db: AsyncSession,
    threshold: int | None,
    window_days: int | None,
    max_articles: int | None,
) -> HomepageConfig:
    current = await site_config_dao.get_homepage_config(db)

    new_threshold = threshold if threshold is not None else current.threshold
    new_window_days = window_days if window_days is not None else current.window_days
    new_max_articles = max_articles if max_articles is not None else current.max_articles

    if new_threshold < 1:
        raise ValidationError("threshold must be at least 1")
    if new_window_days < 1:
        raise ValidationError("window_days must be at least 1")
    if not (1 <= new_max_articles <= 6):
        raise ValidationError("max_articles must be between 1 and 6")

    return await site_config_dao.upsert_homepage_config(
        db,
        threshold=new_threshold,
        window_days=new_window_days,
        max_articles=new_max_articles,
    )

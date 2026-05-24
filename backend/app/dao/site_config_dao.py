from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.site_config import SiteConfig

_HOMEPAGE_DOMAIN = "homepage"

_DEFAULTS = {"threshold": 5, "window_days": 60, "max_articles": 6}


@dataclass
class HomepageConfig:
    threshold: int
    window_days: int
    max_articles: int


async def get_homepage_config(db: AsyncSession) -> HomepageConfig:
    result = await db.execute(
        select(SiteConfig).where(SiteConfig.domain == _HOMEPAGE_DOMAIN)
    )
    row = result.scalar_one_or_none()
    if row is None:
        return HomepageConfig(**_DEFAULTS)
    return HomepageConfig(
        threshold=row.homepage_threshold,
        window_days=row.homepage_window_days,
        max_articles=row.homepage_max_articles,
    )


async def upsert_homepage_config(
    db: AsyncSession,
    threshold: int,
    window_days: int,
    max_articles: int,
) -> HomepageConfig:
    result = await db.execute(
        select(SiteConfig).where(SiteConfig.domain == _HOMEPAGE_DOMAIN)
    )
    row = result.scalar_one_or_none()
    if row is None:
        row = SiteConfig(
            domain=_HOMEPAGE_DOMAIN,
            homepage_threshold=threshold,
            homepage_window_days=window_days,
            homepage_max_articles=max_articles,
        )
        db.add(row)
    else:
        row.homepage_threshold = threshold
        row.homepage_window_days = window_days
        row.homepage_max_articles = max_articles
    await db.flush()
    return HomepageConfig(
        threshold=row.homepage_threshold,
        window_days=row.homepage_window_days,
        max_articles=row.homepage_max_articles,
    )

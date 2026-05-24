from __future__ import annotations

from pydantic import BaseModel, Field


class HomepageConfigSchema(BaseModel):
    threshold: int = Field(default=5, ge=1, description="Min reactions in window for an article to appear")
    window_days: int = Field(default=60, ge=1, description="Rolling window in days for counting reactions")
    max_articles: int = Field(default=6, ge=1, le=6, description="Max articles shown (1–6)")


class HomepageConfigPatchSchema(BaseModel):
    threshold: int | None = Field(default=None, ge=1)
    window_days: int | None = Field(default=None, ge=1)
    max_articles: int | None = Field(default=None, ge=1, le=6)

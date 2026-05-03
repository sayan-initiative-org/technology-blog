from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class SearchHighlight(BaseModel):
    title: str | None = None
    summary: str | None = None


class SearchResultSchema(BaseModel):
    id: str
    title: str
    summary: str | None
    slug: str
    published_at: datetime | None
    quarter: str | None  # theme_title or None
    highlights: SearchHighlight = SearchHighlight()

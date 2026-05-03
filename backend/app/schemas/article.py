from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class QuarterSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    year: int
    quarter_number: int
    theme_title: str | None


class ArticleCardSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    summary: str | None
    reaction_count: int
    tags: str  # JSON array string — client parses
    is_curated_pick: bool
    published_at: datetime | None
    deleted_at: datetime | None
    quarter: QuarterSchema | None
    reading_time_minutes: int = Field(default=1)


class ArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    summary: str | None
    body_json: str | None
    status: str
    reaction_count: int
    tags: str
    related_ids: str
    is_curated_pick: bool
    published_at: datetime | None
    created_at: datetime
    updated_at: datetime
    quarter: QuarterSchema | None
    related_articles: list[ArticleCardSchema] = Field(default_factory=list)
    reading_time_minutes: int = Field(default=1)


class ArticleAdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    title: str
    summary: str | None
    body_json: str | None
    status: str
    reaction_count: int
    tags: str
    related_ids: str
    is_curated_pick: bool
    source_filename: str | None
    source_file_path: str | None
    published_at: datetime | None
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime
    quarter: QuarterSchema | None
    reading_time_minutes: int = Field(default=1)


class ArticleUpdateSchema(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=500)
    summary: str | None = Field(default=None, max_length=1000)
    body_json: str | None = None
    tags: str | None = None  # JSON array string
    related_ids: str | None = None  # JSON array string
    quarter_theme_title: str | None = None
    is_curated_pick: bool | None = None
    updated_at: datetime | None = None  # last-write guard: client echoes back the current value


class HomePageResponse(BaseModel):
    latest: list[ArticleCardSchema]
    most_popular: list[ArticleCardSchema]
    curated_picks: list[ArticleCardSchema]


class ArchiveQuarterGroup(BaseModel):
    quarter: QuarterSchema
    articles: list[ArticleCardSchema]


class ArchiveResponse(BaseModel):
    quarters: list[ArchiveQuarterGroup]

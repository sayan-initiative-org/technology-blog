from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.comment import Comment
    from app.models.reaction import Reaction


def _new_uuid() -> str:
    return str(uuid4())


class Quarter(Base):
    __tablename__ = "quarters"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    year: Mapped[int]
    quarter_number: Mapped[int]  # 1–4
    theme_title: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    articles: Mapped[list[Article]] = relationship(back_populates="quarter")


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    slug: Mapped[str] = mapped_column(unique=True, index=True)
    title: Mapped[str]
    summary: Mapped[str | None]
    body_json: Mapped[str | None]  # JSON string (TipTap JSON)
    # draft | submitted | revisions_requested | published
    status: Mapped[str] = mapped_column(default="draft")
    reaction_count: Mapped[int] = mapped_column(default=0)
    tags: Mapped[str] = mapped_column(default="[]")  # JSON array string
    related_ids: Mapped[str] = mapped_column(default="[]")  # JSON array of UUID strings
    is_curated_pick: Mapped[bool] = mapped_column(default=False)
    source_filename: Mapped[str | None]
    source_file_path: Mapped[str | None]
    quarter_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("quarters.id"), nullable=True
    )
    # Contributor ownership — NULL for admin-authored articles
    author_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, default=None
    )
    # Super-admin revision notes returned to contributor
    revision_notes: Mapped[str | None] = mapped_column(Text, nullable=True, default=None)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

    quarter: Mapped[Quarter | None] = relationship(back_populates="articles")
    reactions: Mapped[list[Reaction]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )
    comments: Mapped[list[Comment]] = relationship(
        back_populates="article", cascade="all, delete-orphan"
    )

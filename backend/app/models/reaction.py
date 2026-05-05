from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.article import Article


def _new_uuid() -> str:
    return str(uuid4())


class Reaction(Base):
    __tablename__ = "reactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    article_id: Mapped[str] = mapped_column(String(36), ForeignKey("articles.id"))
    session_token: Mapped[str] = mapped_column(index=True)
    emoji: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    article: Mapped[Article] = relationship(back_populates="reactions")

    __table_args__ = (UniqueConstraint("article_id", "session_token"),)

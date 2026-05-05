from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.article import Article


def _new_uuid() -> str:
    return str(uuid4())


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    article_id: Mapped[str] = mapped_column(String(36), ForeignKey("articles.id"))
    parent_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("comments.id"), nullable=True
    )
    is_author: Mapped[bool] = mapped_column(default=False)
    author_name: Mapped[str]
    email: Mapped[str | None]
    body: Mapped[str]
    status: Mapped[str] = mapped_column(default="pending")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())

    article: Mapped[Article] = relationship(back_populates="comments")
    replies: Mapped[list[Comment]] = relationship(
        "Comment",
        foreign_keys=[parent_id],
        back_populates="parent",
    )
    parent: Mapped[Comment | None] = relationship(
        "Comment",
        foreign_keys=[parent_id],
        back_populates="replies",
        remote_side="Comment.id",
    )


class CommentAuditLog(Base):
    __tablename__ = "comment_audit_log"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    comment_id: Mapped[str] = mapped_column(String(36), ForeignKey("comments.id"))
    action: Mapped[str]
    performed_by: Mapped[str]
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now())
    previous_status: Mapped[str]
    new_status: Mapped[str]

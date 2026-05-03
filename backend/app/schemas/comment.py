from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CommentSubmitSchema(BaseModel):
    author_name: str = Field(min_length=1, max_length=100)
    email: EmailStr | None = None
    body: str = Field(min_length=1, max_length=2000)


class CommentSchema(BaseModel):
    """Public-facing comment schema — never exposes email."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    article_id: str
    parent_id: str | None
    is_author: bool
    author_name: str
    body: str
    status: str
    created_at: datetime
    replies: list[CommentSchema] = Field(default_factory=list)


class CommentAdminSchema(BaseModel):
    """Admin comment schema — includes email."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    article_id: str
    parent_id: str | None
    is_author: bool
    author_name: str
    email: str | None
    body: str
    status: str
    created_at: datetime
    replies: list[CommentAdminSchema] = Field(default_factory=list)


class CommentReplySchema(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


# Required for self-referential models
CommentSchema.model_rebuild()
CommentAdminSchema.model_rebuild()

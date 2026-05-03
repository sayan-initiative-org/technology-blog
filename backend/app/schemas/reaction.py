from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ReactionSubmitSchema(BaseModel):
    session_token: str
    reaction_type: Literal["like", "clap", "celebrate"] | None = None


class ReactionCountsSchema(BaseModel):
    article_id: str
    like: int = 0
    clap: int = 0
    celebrate: int = 0
    total: int = 0
    user_reaction: str | None = None  # current reaction for this session, or null

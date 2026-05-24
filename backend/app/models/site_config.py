from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _new_uuid() -> str:
    return str(uuid4())


class SiteConfig(Base):
    __tablename__ = "site_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    domain: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    homepage_threshold: Mapped[int] = mapped_column(Integer, default=5)
    homepage_window_days: Mapped[int] = mapped_column(Integer, default=60)
    homepage_max_articles: Mapped[int] = mapped_column(Integer, default=6)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=func.now(), onupdate=func.now()
    )

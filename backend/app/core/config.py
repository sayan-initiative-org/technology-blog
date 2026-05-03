from __future__ import annotations

import secrets

from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./data/blog.db"
    uploads_dir: str = "./data/uploads"
    meilisearch_url: str = "http://localhost:7700"
    meilisearch_api_key: str | None = None
    admin_token: str  # required — legacy static token, kept as transition shim
    cors_origins: list[str] = ["http://localhost:5173"]

    # JWT auth
    jwt_secret: str = ""  # if blank, a dev-only random secret is generated below
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 24 * 7  # 7 days

    model_config = ConfigDict(env_file=".env")


settings = Settings()

# Dev-only fallback: generate a random secret if none is configured. In
# production the operator MUST set JWT_SECRET — issued tokens will otherwise
# be invalidated on every restart.
if not settings.jwt_secret:
    settings.jwt_secret = secrets.token_urlsafe(48)

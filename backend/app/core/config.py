from __future__ import annotations

import secrets
from pathlib import Path

from pydantic import ConfigDict, field_validator
from pydantic_settings import BaseSettings

# Resolve .env relative to this file so it is found regardless of the
# working directory the process was started from.
_ENV_FILE = Path(__file__).parent.parent.parent / ".env"


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://localhost/blog"
    uploads_dir: str = "./data/uploads"
    admin_token: str  # required — legacy static token, kept as transition shim
    cors_origins: list[str] = ["http://localhost:5173"]

    # JWT auth
    jwt_secret: str = ""  # if blank, a dev-only random secret is generated below
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 24 * 7  # 7 days

    # Contributor onboarding
    super_admin_email: str  # required — SUPER_ADMIN_EMAIL env var
    super_admin_name: str = "Super Admin"
    super_admin_password: str  # required — SUPER_ADMIN_PASSWORD, one-time bootstrap credential

    @field_validator("super_admin_email", "super_admin_password")
    @classmethod
    def _must_not_be_empty(cls, v: str, info: object) -> str:
        if not v.strip():
            field = getattr(info, "field_name", "field")
            raise ValueError(f"{field} must not be empty — set the env var before starting")
        return v

    # Set DEV_MODE=true locally to skip cloud-storage checks and use local disk.
    dev_mode: bool = False

    # Logging
    # LOG_LEVEL: DEBUG | TRACE | INFO | WARNING | ERROR | CRITICAL  (default INFO)
    log_level: str = "INFO"
    # LOG_JSON=true  → emit newline-delimited JSON to stdout (production default)
    log_json: bool = True
    # LOG_CONSOLE=true → emit coloured human-readable lines to stderr (dev default)
    log_console: bool = False

    model_config = ConfigDict(env_file=str(_ENV_FILE), env_file_encoding="utf-8")


settings = Settings()

# Dev-only fallback: generate a random secret if none is configured. In
# production the operator MUST set JWT_SECRET — issued tokens will otherwise
# be invalidated on every restart.
if not settings.jwt_secret:
    settings.jwt_secret = secrets.token_urlsafe(48)

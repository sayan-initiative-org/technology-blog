from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.api.v1 import (
    admin_articles,
    admin_comments,
    admin_templates,
    admin_upload,
    articles,
    auth,
    comments,
    home,
    reactions,
    search,
)
from app.core.config import settings
from app.core.rate_limit import limiter
from app.core.search import meilisearch_client
from app.models import (  # noqa: F401 — ensure models are registered
    Article,
    Comment,
    CommentAuditLog,
    Quarter,
    Reaction,
    User,
)

logger = logging.getLogger(__name__)


def _run_migrations() -> None:
    alembic_cfg = AlembicConfig("alembic.ini")
    alembic_command.upgrade(alembic_cfg, "head")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Apply any pending Alembic migrations before accepting traffic
    try:
        _run_migrations()
        logger.info("Database migrations applied.")
    except Exception:
        logger.exception("Failed to apply database migrations — starting anyway.")

    # Ensure Meilisearch index exists
    try:
        await meilisearch_client.ensure_index()
    except Exception:
        logger.warning("Could not connect to Meilisearch on startup; search will be unavailable.")

    yield


app = FastAPI(
    title="Technology Blog API",
    version="1.0.0",
    description="Backend API for the personal technology blog portal.",
    lifespan=lifespan,
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Rate limiter ───────────────────────────────────────────────────────────────
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"code": "rate_limited", "message": "Too many requests, please wait"},
    )


# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(home.router, prefix="/api")
app.include_router(auth.router, prefix="/api/auth")
app.include_router(articles.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(reactions.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(admin_upload.router, prefix="/api/admin")
app.include_router(admin_articles.router, prefix="/api/admin")
app.include_router(admin_comments.router, prefix="/api/admin")
app.include_router(admin_templates.router, prefix="/api/admin")


@app.get("/health", tags=["health"], summary="Health check")
async def health() -> dict:  # type: ignore[type-arg]
    return {"status": "ok"}

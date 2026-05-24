from __future__ import annotations

import logging
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from typing import AsyncIterator

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.logging import configure_logging

configure_logging()

from app.api.v1 import (
    admin_articles,
    admin_comments,
    admin_contributors,
    admin_site_config,
    admin_templates,
    admin_upload,
    admin_users,
    articles,
    auth,
    comments,
    contributor_articles,
    contributor_signup,
    contributor_upload,
    home,
    reactions,
    search,
)
from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.core.rate_limit import limiter
from app.dao import user_dao
from app.models import (  # noqa: F401 — ensure models are registered
    Article,
    Comment,
    CommentAuditLog,
    ContributorApplication,
    Quarter,
    Reaction,
    SiteConfig,
    User,
)

logger = logging.getLogger(__name__)


def _run_migrations_sync() -> None:
    alembic_cfg = AlembicConfig("alembic.ini")
    alembic_command.upgrade(alembic_cfg, "head")


async def _run_migrations() -> None:
    # Alembic's online mode calls asyncio.run() internally, which fails inside a
    # running event loop. Run it in a thread pool so it gets its own event loop.
    loop = asyncio.get_running_loop()
    with ThreadPoolExecutor(max_workers=1) as pool:
        await loop.run_in_executor(pool, _run_migrations_sync)


async def _seed_super_admin() -> None:
    """
    Idempotent startup hook: ensure the configured super-admin account exists and
    has role='super_admin'. Creates the account if it doesn't exist yet (using
    SUPER_ADMIN_PASSWORD with must_change_password=True so the bootstrap credential
    is replaced on first login); if it does exist, only promotes the role if needed.
    Both SUPER_ADMIN_EMAIL and SUPER_ADMIN_PASSWORD are required — config validation
    fails fast at startup if either is missing.
    """
    from app.core.security import hash_password
    async with AsyncSessionLocal() as db:
        user = await user_dao.get_by_email(db, settings.super_admin_email)
        if user is None:
            user = await user_dao.create(
                db,
                email=settings.super_admin_email,
                name=settings.super_admin_name,
                password_hash=hash_password(settings.super_admin_password),
                role="super_admin",
                must_change_password=True,
            )
            await db.commit()
            logger.info("Created super_admin account for %s.", settings.super_admin_email)
        elif user.role != "super_admin":
            await user_dao.update_role(db, user, "super_admin")
            await db.commit()
            logger.info("Promoted %s to super_admin.", settings.super_admin_email)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Apply any pending Alembic migrations before accepting traffic
    try:
        await asyncio.wait_for(_run_migrations(), timeout=30)
        logger.info("Database migrations applied.")
    except Exception:
        logger.exception("Failed to apply database migrations — starting anyway.")

    try:
        await asyncio.wait_for(_seed_super_admin(), timeout=10)
    except asyncio.TimeoutError:
        logger.error("Database seed timed out — is PostgreSQL reachable?")
        raise RuntimeError("Cannot reach the database at startup")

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


@app.exception_handler(Exception)
async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"code": "internal_error", "message": "An unexpected error occurred"},
    )


# ── Routers ────────────────────────────────────────────────────────────────────
app.include_router(home.router, prefix="/api")
app.include_router(auth.router, prefix="/api/auth")
app.include_router(articles.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(reactions.router, prefix="/api")
app.include_router(comments.router, prefix="/api")
app.include_router(contributor_signup.router, prefix="/api")
app.include_router(contributor_articles.router, prefix="/api")
app.include_router(contributor_upload.router, prefix="/api")
app.include_router(admin_upload.router, prefix="/api/admin")
app.include_router(admin_articles.router, prefix="/api/admin")
app.include_router(admin_comments.router, prefix="/api/admin")
app.include_router(admin_templates.router, prefix="/api/admin")
app.include_router(admin_contributors.router, prefix="/api/admin")
app.include_router(admin_users.router, prefix="/api/admin")
app.include_router(admin_site_config.router, prefix="/api/admin")


@app.get("/health", tags=["health"], summary="Health check")
async def health() -> dict:  # type: ignore[type-arg]
    return {"status": "ok"}

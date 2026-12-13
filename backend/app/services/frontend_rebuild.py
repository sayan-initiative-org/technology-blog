"""Trigger a frontend rebuild after the set of published articles changes.

The sitemap and the prerendered article pages are produced at frontend build
time, so a post published from the admin UI is invisible to crawlers until the
next build. `schedule_frontend_rebuild()` fires a GitHub `workflow_dispatch`
for deploy-frontend.yml.

It is fire-and-forget: it never raises into the request, and failures are only
logged. Calls within `frontend_rebuild_debounce_seconds` of each other collapse
into a single dispatch (the workflow's own `concurrency` group covers whatever
slips through, e.g. across machines).
"""
from __future__ import annotations

import asyncio
import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

_pending: asyncio.Task[None] | None = None


async def dispatch_frontend_deploy() -> bool:
    """POST the workflow_dispatch. Returns True on success; never raises."""
    if not settings.github_deploy_token:
        logger.info("Frontend rebuild skipped: GITHUB_DEPLOY_TOKEN is not set")
        return False

    url = (
        f"https://api.github.com/repos/{settings.github_deploy_repo}"
        f"/actions/workflows/{settings.github_deploy_workflow}/dispatches"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {settings.github_deploy_token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, headers=headers, json={"ref": settings.github_deploy_ref})
    except httpx.HTTPError as exc:
        logger.warning("Frontend rebuild dispatch failed: %s", exc)
        return False

    if resp.status_code != 204:
        logger.warning(
            "Frontend rebuild dispatch rejected: status=%s body=%s",
            resp.status_code,
            resp.text[:300],
        )
        return False

    logger.info(
        "Frontend rebuild dispatched: workflow=%s ref=%s",
        settings.github_deploy_workflow,
        settings.github_deploy_ref,
    )
    return True


async def _dispatch_after_delay(delay: float) -> None:
    await asyncio.sleep(delay)
    try:
        await dispatch_frontend_deploy()
    except Exception:  # never let a background task die with an unlogged error
        logger.exception("Frontend rebuild dispatch crashed")


def schedule_frontend_rebuild(reason: str) -> None:
    """Request a rebuild; restarts the debounce window if one is pending."""
    global _pending
    if _pending is not None and not _pending.done():
        _pending.cancel()
    logger.info(
        "Frontend rebuild scheduled in %ss: %s",
        settings.frontend_rebuild_debounce_seconds,
        reason,
    )
    _pending = asyncio.get_running_loop().create_task(
        _dispatch_after_delay(settings.frontend_rebuild_debounce_seconds)
    )

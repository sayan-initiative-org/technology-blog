from __future__ import annotations

import asyncio
import json

import httpx
import pytest
from httpx import AsyncClient

from app.api.v1 import admin_articles
from app.core.config import settings
from app.services import frontend_rebuild

pytestmark = pytest.mark.asyncio

ADMIN_HDR = {"Authorization": "Bearer test-legacy-admin-token"}


class _GitHub(list):
    """Requests the mock GitHub received; set `.status` to change its reply."""

    status = 204


@pytest.fixture
def github(monkeypatch: pytest.MonkeyPatch) -> _GitHub:
    """Route the dispatcher's httpx client to a mock GitHub."""
    seen = _GitHub()

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(seen.status, text="" if seen.status == 204 else "nope")

    real_client = httpx.AsyncClient

    def client_factory(*args, **kwargs):
        return real_client(*args, transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(frontend_rebuild.httpx, "AsyncClient", client_factory)
    monkeypatch.setattr(settings, "github_deploy_token", "test-token")
    return seen


async def _create_publishable(client: AsyncClient) -> str:
    resp = await client.post("/api/admin/articles", headers=ADMIN_HDR)
    article_id = resp.json()["id"]
    await client.patch(
        f"/api/admin/articles/{article_id}",
        headers=ADMIN_HDR,
        json={"title": "My Article", "summary": "A short summary."},
    )
    return article_id


async def _settle() -> None:
    # Let the debounced background task (debounce=0 in tests) run.
    for _ in range(5):
        await asyncio.sleep(0.01)


# ── dispatch_frontend_deploy ────────────────────────────────────────────────

async def test_dispatch_posts_workflow_dispatch(github: _GitHub) -> None:
    assert await frontend_rebuild.dispatch_frontend_deploy() is True

    assert len(github) == 1
    req = github[0]
    assert req.method == "POST"
    assert str(req.url) == (
        "https://api.github.com/repos/sayan-initiative-org/technology-blog"
        "/actions/workflows/deploy-frontend.yml/dispatches"
    )
    assert req.headers["Authorization"] == "Bearer test-token"
    assert json.loads(req.content) == {"ref": "main"}


async def test_dispatch_without_token_makes_no_request(github: _GitHub, monkeypatch) -> None:
    monkeypatch.setattr(settings, "github_deploy_token", "")
    assert await frontend_rebuild.dispatch_frontend_deploy() is False
    assert github == []


async def test_dispatch_rejected_by_github_returns_false(github: _GitHub, caplog) -> None:
    github.status = 401
    assert await frontend_rebuild.dispatch_frontend_deploy() is False
    assert "rejected: status=401" in caplog.text


async def test_dispatch_network_error_returns_false(monkeypatch, caplog) -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("unreachable", request=request)

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        frontend_rebuild.httpx,
        "AsyncClient",
        lambda *a, **kw: real_client(*a, transport=httpx.MockTransport(boom), **kw),
    )
    monkeypatch.setattr(settings, "github_deploy_token", "test-token")
    assert await frontend_rebuild.dispatch_frontend_deploy() is False
    assert "dispatch failed" in caplog.text


# ── debounce ────────────────────────────────────────────────────────────────

async def test_rapid_schedules_collapse_into_one_dispatch(monkeypatch) -> None:
    calls = 0

    async def fake_dispatch() -> bool:
        nonlocal calls
        calls += 1
        return True

    monkeypatch.setattr(frontend_rebuild, "dispatch_frontend_deploy", fake_dispatch)
    monkeypatch.setattr(settings, "frontend_rebuild_debounce_seconds", 0.05)

    for i in range(3):
        frontend_rebuild.schedule_frontend_rebuild(f"publish {i}")
        await asyncio.sleep(0.01)
    await asyncio.sleep(0.15)

    assert calls == 1


# ── endpoint wiring ─────────────────────────────────────────────────────────

async def test_publish_triggers_exactly_one_dispatch(client: AsyncClient, github: _GitHub) -> None:
    article_id = await _create_publishable(client)

    resp = await client.post(f"/api/admin/articles/{article_id}/publish", headers=ADMIN_HDR)
    assert resp.status_code == 200
    await _settle()

    assert len(github) == 1


async def test_publish_succeeds_when_github_fails(client: AsyncClient, github: _GitHub) -> None:
    github.status = 500
    article_id = await _create_publishable(client)

    resp = await client.post(f"/api/admin/articles/{article_id}/publish", headers=ADMIN_HDR)
    await _settle()

    assert resp.status_code == 200
    assert resp.json()["status"] == "published"
    assert len(github) == 1


async def test_unpublish_schedules_rebuild(client: AsyncClient, monkeypatch) -> None:
    reasons: list[str] = []
    monkeypatch.setattr(admin_articles, "schedule_frontend_rebuild", reasons.append)
    article_id = await _create_publishable(client)
    await client.post(f"/api/admin/articles/{article_id}/publish", headers=ADMIN_HDR)

    resp = await client.post(f"/api/admin/articles/{article_id}/unpublish", headers=ADMIN_HDR)

    assert resp.status_code == 200
    assert reasons == [f"published article {article_id}", f"unpublished article {article_id}"]


async def test_failed_publish_does_not_schedule_rebuild(client: AsyncClient, monkeypatch) -> None:
    reasons: list[str] = []
    monkeypatch.setattr(admin_articles, "schedule_frontend_rebuild", reasons.append)
    resp = await client.post("/api/admin/articles", headers=ADMIN_HDR)

    resp = await client.post(f"/api/admin/articles/{resp.json()['id']}/publish", headers=ADMIN_HDR)

    assert resp.status_code == 422
    assert reasons == []

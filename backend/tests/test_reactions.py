from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

ADMIN_HDR = {"Authorization": "Bearer test-legacy-admin-token"}
SESSION = "test-session-token-abc123"


async def _published_article_id(client: AsyncClient) -> str:
    art = (await client.post("/api/admin/articles", headers=ADMIN_HDR)).json()
    await client.patch(
        f"/api/admin/articles/{art['id']}",
        headers=ADMIN_HDR,
        json={"title": "T", "summary": "S"},
    )
    pub = await client.post(f"/api/admin/articles/{art['id']}/publish", headers=ADMIN_HDR)
    return pub.json()["id"]


async def test_get_reactions_on_published_article(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    resp = await client.get(f"/api/articles/{article_id}/reactions?session_token={SESSION}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["like"] == 0
    assert body["clap"] == 0
    assert body["celebrate"] == 0
    assert body["user_reaction"] is None


async def test_post_reaction_like(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    resp = await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": SESSION, "reaction_type": "like"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["like"] == 1
    assert body["user_reaction"] == "like"


async def test_post_reaction_removes_on_null(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": SESSION, "reaction_type": "clap"},
    )
    resp = await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": SESSION, "reaction_type": None},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["clap"] == 0
    assert body["user_reaction"] is None


async def test_post_reaction_changes_type(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": SESSION, "reaction_type": "like"},
    )
    resp = await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": SESSION, "reaction_type": "celebrate"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["like"] == 0
    assert body["celebrate"] == 1
    assert body["user_reaction"] == "celebrate"


async def test_reactions_on_nonexistent_article(client: AsyncClient) -> None:
    resp = await client.get("/api/articles/no-such-id/reactions?session_token=x")
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "not_found"


async def test_post_reaction_on_nonexistent_article(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/articles/no-such-id/reactions",
        json={"session_token": SESSION, "reaction_type": "like"},
    )
    assert resp.status_code == 404


async def test_different_sessions_independent_reactions(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": "session-A", "reaction_type": "like"},
    )
    await client.post(
        f"/api/articles/{article_id}/reactions",
        json={"session_token": "session-B", "reaction_type": "like"},
    )
    counts = (await client.get(f"/api/articles/{article_id}/reactions")).json()
    assert counts["like"] == 2

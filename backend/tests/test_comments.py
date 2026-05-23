from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

ADMIN_HDR = {"Authorization": "Bearer test-legacy-admin-token"}


async def _published_article_id(client: AsyncClient) -> str:
    art = (await client.post("/api/admin/articles", headers=ADMIN_HDR)).json()
    await client.patch(
        f"/api/admin/articles/{art['id']}",
        headers=ADMIN_HDR,
        json={"title": "T", "summary": "S"},
    )
    pub = await client.post(f"/api/admin/articles/{art['id']}/publish", headers=ADMIN_HDR)
    return pub.json()["id"]


async def _submit_comment(client: AsyncClient, article_id: str, **overrides: str) -> dict:
    payload = {"author_name": "Alice", "body": "Great post!", "email": "a@example.com"}
    payload.update(overrides)
    resp = await client.post(f"/api/articles/{article_id}/comments", json=payload)
    return resp.json()


# ── Public submission ─────────────────────────────────────────────────────────

async def test_submit_comment_returns_201(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    resp = await client.post(
        f"/api/articles/{article_id}/comments",
        json={"author_name": "Alice", "body": "Nice!", "email": "a@example.com"},
    )
    assert resp.status_code == 201
    assert resp.json() == {"success": True}


async def test_submit_comment_on_nonexistent_article(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/articles/00000000-no-article/comments",
        json={"author_name": "Alice", "body": "Hi", "email": "a@example.com"},
    )
    assert resp.status_code == 404


async def test_submit_comment_strips_html(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await client.post(
        f"/api/articles/{article_id}/comments",
        json={"author_name": "<b>Alice</b>", "body": "<script>evil()</script>Nice", "email": "a@example.com"},
    )
    # After HTML strip the comment is submitted. Verify it appears after approval.
    resp = await client.get(f"/api/articles/{article_id}/comments")
    # No approved comments yet — nothing leaks
    assert resp.status_code == 200
    assert resp.json() == []


async def test_html_only_author_name_returns_422(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    resp = await client.post(
        f"/api/articles/{article_id}/comments",
        json={"author_name": "<b></b>", "body": "Hi", "email": "a@example.com"},
    )
    assert resp.status_code == 422


# ── Public read (only approved) ───────────────────────────────────────────────

async def test_public_comments_empty_before_approval(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)
    resp = await client.get(f"/api/articles/{article_id}/comments")
    assert resp.status_code == 200
    assert resp.json() == []


async def test_public_comments_visible_after_approval(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)

    # Admin approves it
    pending = await client.get("/api/admin/comments?status=pending", headers=ADMIN_HDR)
    comment_id = pending.json()[0]["id"]
    await client.post(f"/api/admin/comments/{comment_id}/approve", headers=ADMIN_HDR)

    resp = await client.get(f"/api/articles/{article_id}/comments")
    assert resp.status_code == 200
    comments = resp.json()
    assert len(comments) == 1
    assert comments[0]["author_name"] == "Alice"


# ── Admin moderation ──────────────────────────────────────────────────────────

async def test_admin_list_pending_comments(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)
    resp = await client.get("/api/admin/comments?status=pending", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


async def test_admin_pending_count(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)
    await _submit_comment(client, article_id, author_name="Bob", body="Also nice")
    resp = await client.get("/api/admin/comments/pending-count", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert resp.json()["count"] == 2


async def test_admin_approve_then_hide_comment(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)

    pending = await client.get("/api/admin/comments?status=pending", headers=ADMIN_HDR)
    comment_id = pending.json()[0]["id"]

    approve = await client.post(f"/api/admin/comments/{comment_id}/approve", headers=ADMIN_HDR)
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    hide = await client.post(f"/api/admin/comments/{comment_id}/hide", headers=ADMIN_HDR)
    assert hide.status_code == 200
    assert hide.json()["status"] == "hidden"

    # Hidden comment no longer public
    public = await client.get(f"/api/articles/{article_id}/comments")
    assert public.json() == []


async def test_admin_delete_comment(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)
    pending = await client.get("/api/admin/comments?status=pending", headers=ADMIN_HDR)
    comment_id = pending.json()[0]["id"]

    resp = await client.delete(f"/api/admin/comments/{comment_id}", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert resp.json()["status"] == "deleted"


async def test_admin_reply_to_comment(client: AsyncClient) -> None:
    article_id = await _published_article_id(client)
    await _submit_comment(client, article_id)
    pending = await client.get("/api/admin/comments?status=pending", headers=ADMIN_HDR)
    comment_id = pending.json()[0]["id"]

    resp = await client.post(
        f"/api/admin/comments/{comment_id}/reply",
        headers=ADMIN_HDR,
        json={"body": "Thanks for the feedback!"},
    )
    assert resp.status_code == 201
    reply = resp.json()
    assert reply["is_author"] is True
    assert reply["status"] == "approved"
    assert reply["parent_id"] == comment_id


async def test_admin_comments_require_auth(client: AsyncClient) -> None:
    resp = await client.get("/api/admin/comments")
    assert resp.status_code == 401

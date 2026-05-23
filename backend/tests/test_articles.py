from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

ADMIN_HDR = {"Authorization": "Bearer test-legacy-admin-token"}


async def _create_article(client: AsyncClient) -> dict:
    resp = await client.post("/api/admin/articles", headers=ADMIN_HDR)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _publish(client: AsyncClient, article_id: str) -> dict:
    # give the article required fields first
    await client.patch(
        f"/api/admin/articles/{article_id}",
        headers=ADMIN_HDR,
        json={"title": "My Article", "summary": "A short summary."},
    )
    resp = await client.post(f"/api/admin/articles/{article_id}/publish", headers=ADMIN_HDR)
    assert resp.status_code == 200, resp.text
    return resp.json()


# ── Home / Archive ────────────────────────────────────────────────────────────

async def test_home_returns_empty_sections_when_no_articles(client: AsyncClient) -> None:
    resp = await client.get("/api/home")
    assert resp.status_code == 200
    body = resp.json()
    assert "latest" in body
    assert "most_popular" in body
    assert "curated_picks" in body
    assert body["latest"] == []


async def test_archive_returns_empty_when_no_articles(client: AsyncClient) -> None:
    resp = await client.get("/api/archive")
    assert resp.status_code == 200
    assert resp.json()["quarters"] == []


# ── Admin CRUD ────────────────────────────────────────────────────────────────

async def test_admin_create_article_returns_draft(client: AsyncClient) -> None:
    article = await _create_article(client)
    assert article["status"] == "draft"
    assert article["title"] == "Untitled"
    assert "id" in article


async def test_admin_list_articles_empty(client: AsyncClient) -> None:
    resp = await client.get("/api/admin/articles", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert resp.json() == []


async def test_admin_list_articles_after_create(client: AsyncClient) -> None:
    await _create_article(client)
    resp = await client.get("/api/admin/articles", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


async def test_admin_get_article(client: AsyncClient) -> None:
    created = await _create_article(client)
    resp = await client.get(f"/api/admin/articles/{created['id']}", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert resp.json()["id"] == created["id"]


async def test_admin_get_article_not_found(client: AsyncClient) -> None:
    resp = await client.get("/api/admin/articles/nonexistent-id", headers=ADMIN_HDR)
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "not_found"


async def test_admin_update_article_patch(client: AsyncClient) -> None:
    article = await _create_article(client)
    resp = await client.patch(
        f"/api/admin/articles/{article['id']}",
        headers=ADMIN_HDR,
        json={"title": "Updated Title"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated Title"


async def test_admin_update_article_put(client: AsyncClient) -> None:
    article = await _create_article(client)
    resp = await client.put(
        f"/api/admin/articles/{article['id']}",
        headers=ADMIN_HDR,
        json={"title": "PUT Title"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "PUT Title"


# ── Publish / Unpublish ───────────────────────────────────────────────────────

async def test_admin_publish_article(client: AsyncClient) -> None:
    article = await _create_article(client)
    body = await _publish(client, article["id"])
    assert body["status"] == "published"
    assert body["published_at"] is not None


async def test_admin_publish_without_title_summary_returns_422(client: AsyncClient) -> None:
    article = await _create_article(client)
    resp = await client.post(f"/api/admin/articles/{article['id']}/publish", headers=ADMIN_HDR)
    assert resp.status_code == 422
    assert resp.json()["detail"]["code"] == "validation_error"


async def test_admin_unpublish_article(client: AsyncClient) -> None:
    article = await _create_article(client)
    await _publish(client, article["id"])
    resp = await client.post(f"/api/admin/articles/{article['id']}/unpublish", headers=ADMIN_HDR)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "draft"
    assert body["published_at"] is None


async def test_published_article_appears_in_home(client: AsyncClient) -> None:
    article = await _create_article(client)
    await _publish(client, article["id"])
    resp = await client.get("/api/home")
    assert resp.status_code == 200
    slugs = [a["slug"] for a in resp.json()["latest"]]
    assert article["slug"] in slugs


async def test_published_article_accessible_by_slug(client: AsyncClient) -> None:
    article = await _create_article(client)
    published = await _publish(client, article["id"])
    resp = await client.get(f"/api/articles/{published['slug']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == published["id"]


async def test_unpublished_article_not_accessible_by_slug(client: AsyncClient) -> None:
    article = await _create_article(client)
    resp = await client.get(f"/api/articles/{article['slug']}")
    assert resp.status_code == 404


# ── Soft delete / restore / hard delete ──────────────────────────────────────

async def test_admin_soft_delete_and_restore(client: AsyncClient) -> None:
    article = await _create_article(client)
    article_id = article["id"]

    del_resp = await client.delete(f"/api/admin/articles/{article_id}", headers=ADMIN_HDR)
    assert del_resp.status_code == 200

    # Soft-deleted article not in default listing
    list_resp = await client.get("/api/admin/articles", headers=ADMIN_HDR)
    ids = [a["id"] for a in list_resp.json()]
    assert article_id not in ids

    # Appears in ?status=deleted
    del_list = await client.get("/api/admin/articles?status=deleted", headers=ADMIN_HDR)
    ids_deleted = [a["id"] for a in del_list.json()]
    assert article_id in ids_deleted

    # Restore
    restore_resp = await client.post(f"/api/admin/articles/{article_id}/restore", headers=ADMIN_HDR)
    assert restore_resp.status_code == 200

    list_after = await client.get("/api/admin/articles", headers=ADMIN_HDR)
    assert article_id in [a["id"] for a in list_after.json()]


async def test_admin_hard_delete_requires_soft_delete_first(client: AsyncClient) -> None:
    article = await _create_article(client)
    resp = await client.delete(f"/api/admin/articles/{article['id']}/permanent", headers=ADMIN_HDR)
    assert resp.status_code == 422


async def test_admin_hard_delete_after_soft_delete(client: AsyncClient) -> None:
    article = await _create_article(client)
    article_id = article["id"]
    await client.delete(f"/api/admin/articles/{article_id}", headers=ADMIN_HDR)
    resp = await client.delete(f"/api/admin/articles/{article_id}/permanent", headers=ADMIN_HDR)
    assert resp.status_code == 204

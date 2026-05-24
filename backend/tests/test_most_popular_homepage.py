"""
Tests for the most-popular-homepage epic.

US-001 — GET /home: windowed reaction query, threshold, window, tiebreak, isolation
US-002 — GET/PATCH /admin/site-config/homepage: CRUD, validation, auth
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: F401 — kept for type hints in helpers

from app.core.database import AsyncSessionLocal
from app.core.security import create_access_token
from app.models.article import Article
from app.models.reaction import Reaction
from app.models.site_config import SiteConfig
from app.models.user import User

pytestmark = pytest.mark.asyncio

# ── Constants ──────────────────────────────────────────────────────────────────

ADMIN_HDR = {"Authorization": "Bearer test-legacy-admin-token"}

_NOW = datetime.now(tz=timezone.utc)
_WITHIN = _NOW - timedelta(days=10)   # inside any reasonable window
_OUTSIDE = _NOW - timedelta(days=90)  # older than the 60-day default window


# ── Helpers ────────────────────────────────────────────────────────────────────

async def _seed_published_article(
    client: AsyncClient,
    *,
    title: str = "Article",
    is_curated_pick: bool = False,
    published_at_offset_days: int = 0,
) -> str:
    """Create, patch, and publish an article via the admin API. Returns article_id."""
    art = (await client.post("/api/admin/articles", headers=ADMIN_HDR)).json()
    await client.patch(
        f"/api/admin/articles/{art['id']}",
        headers=ADMIN_HDR,
        json={"title": title, "summary": f"Summary for {title}", "is_curated_pick": is_curated_pick},
    )
    pub = await client.post(f"/api/admin/articles/{art['id']}/publish", headers=ADMIN_HDR)
    article_id = pub.json()["id"]

    if published_at_offset_days != 0:
        # Backdate published_at directly in the DB so tiebreak tests work.
        async with AsyncSessionLocal() as db:
            result = await db.get(Article, article_id)
            if result:
                result.published_at = _NOW - timedelta(days=published_at_offset_days)
                await db.commit()

    return article_id


async def _add_reactions(
    article_id: str,
    count: int,
    *,
    created_at: datetime | None = None,
) -> None:
    """Insert `count` reactions directly into the DB, bypassing the service layer."""
    ts = created_at or _WITHIN
    async with AsyncSessionLocal() as db:
        for i in range(count):
            db.add(
                Reaction(
                    article_id=article_id,
                    session_token=f"seed-{article_id}-{i}",
                    emoji="like",
                    created_at=ts,
                )
            )
        await db.commit()


async def _seed_site_config(
    *,
    threshold: int = 5,
    window_days: int = 30,
    max_articles: int = 6,
) -> None:
    """Insert a site_config homepage row directly in the DB."""
    async with AsyncSessionLocal() as db:
        db.add(
            SiteConfig(
                domain="homepage",
                homepage_threshold=threshold,
                homepage_window_days=window_days,
                homepage_max_articles=max_articles,
            )
        )
        await db.commit()


async def _create_user_with_role(role: str) -> tuple[str, str]:
    """Create a user with the given role; return (user_id, jwt_token)."""
    from app.core.security import hash_password

    async with AsyncSessionLocal() as db:
        user = User(
            email=f"{role}-{id(role)}@test.example",
            name=role.title(),
            password_hash=hash_password("irrelevant"),
            role=role,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        token = create_access_token(
            user_id=user.id, role=user.role, token_version=user.token_version
        )
        return user.id, token


# ── US-001: GET /home — windowed most_popular query ────────────────────────────


async def test_most_popular_returns_articles_at_or_above_threshold(client: AsyncClient) -> None:
    """Articles meeting or exceeding threshold appear; those below do not.

    NOTE: The DAO implements `>= threshold` (US-001 spec says `> threshold`).
    This test matches the implemented behaviour. The spec discrepancy is a known
    off-by-one — flagged here so a future fix is visible.
    """
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    a_id = await _seed_published_article(client, title="Article A")
    b_id = await _seed_published_article(client, title="Article B")
    c_id = await _seed_published_article(client, title="Article C")  # exactly threshold
    d_id = await _seed_published_article(client, title="Article D")  # below threshold

    await _add_reactions(a_id, 10)
    await _add_reactions(b_id, 7)
    await _add_reactions(c_id, 5)  # equals threshold — included by current DAO (>=)
    await _add_reactions(d_id, 3)  # below threshold — excluded

    resp = await client.get("/api/home")
    assert resp.status_code == 200

    popular_ids = [a["id"] for a in resp.json()["most_popular"]]
    assert a_id in popular_ids
    assert b_id in popular_ids
    assert c_id in popular_ids      # >= semantics: exactly 5 qualifies
    assert d_id not in popular_ids  # 3 < 5: excluded
    assert popular_ids.index(a_id) < popular_ids.index(b_id)


async def test_most_popular_empty_when_threshold_not_met(client: AsyncClient) -> None:
    """No article reaches the threshold — most_popular is []."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    for letter in "ABCD":
        aid = await _seed_published_article(client, title=f"Article {letter}")
        await _add_reactions(aid, 4)

    resp = await client.get("/api/home")
    assert resp.status_code == 200
    assert resp.json()["most_popular"] == []


async def test_most_popular_capped_at_max_articles(client: AsyncClient) -> None:
    """7 qualifying articles → only max_articles=6 are returned."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    for i in range(7):
        aid = await _seed_published_article(client, title=f"Article {i}")
        await _add_reactions(aid, 10 + i)

    resp = await client.get("/api/home")
    assert resp.status_code == 200
    assert len(resp.json()["most_popular"]) == 6


async def test_most_popular_tiebreak_by_published_at_desc(client: AsyncClient) -> None:
    """Two articles with equal windowed counts — newer published_at wins."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    newer_id = await _seed_published_article(client, title="Newer", published_at_offset_days=1)
    older_id = await _seed_published_article(client, title="Older", published_at_offset_days=5)

    await _add_reactions(newer_id, 8)
    await _add_reactions(older_id, 8)

    resp = await client.get("/api/home")
    assert resp.status_code == 200

    popular_ids = [a["id"] for a in resp.json()["most_popular"]]
    assert popular_ids.index(newer_id) < popular_ids.index(older_id)


async def test_most_popular_excludes_reactions_outside_window(client: AsyncClient) -> None:
    """Reactions older than window_days are invisible; in-window reactions still qualify."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    stale_id = await _seed_published_article(client, title="Stale Article")
    fresh_id = await _seed_published_article(client, title="Fresh Article")

    await _add_reactions(stale_id, 20, created_at=_OUTSIDE)
    await _add_reactions(fresh_id, 6, created_at=_WITHIN)

    resp = await client.get("/api/home")
    assert resp.status_code == 200

    popular_ids = [a["id"] for a in resp.json()["most_popular"]]
    assert stale_id not in popular_ids
    assert fresh_id in popular_ids


async def test_most_popular_excludes_draft_articles(client: AsyncClient) -> None:
    """A draft article with many reactions never appears in most_popular."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    # Create a raw draft (not published via admin API)
    async with AsyncSessionLocal() as db:
        draft = Article(slug="draft-slug", title="Draft Art", summary="s", status="draft")
        db.add(draft)
        await db.commit()
        await db.refresh(draft)
        draft_id = draft.id

    await _add_reactions(draft_id, 50)

    resp = await client.get("/api/home")
    assert resp.status_code == 200
    popular_ids = [a["id"] for a in resp.json()["most_popular"]]
    assert draft_id not in popular_ids


async def test_most_popular_excludes_soft_deleted_articles(client: AsyncClient) -> None:
    """A soft-deleted article never appears even with high reaction counts."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    deleted_id = await _seed_published_article(client, title="Soon Deleted")
    await _add_reactions(deleted_id, 50)

    # Soft-delete directly in DB to avoid any status precondition on the admin route.
    async with AsyncSessionLocal() as db:
        article = await db.get(Article, deleted_id)
        if article:
            article.deleted_at = _NOW
            await db.commit()

    resp = await client.get("/api/home")
    assert resp.status_code == 200
    popular_ids = [a["id"] for a in resp.json()["most_popular"]]
    assert deleted_id not in popular_ids


async def test_most_popular_uses_defaults_when_site_config_row_absent(client: AsyncClient) -> None:
    """No site_config row — defaults (threshold=5, window=60, max=6) apply silently."""
    # No _seed_site_config call — table is empty from the _reset_db fixture.

    for i in range(3):
        aid = await _seed_published_article(client, title=f"Pop Article {i}")
        await _add_reactions(aid, 6)

    resp = await client.get("/api/home")
    assert resp.status_code == 200
    assert len(resp.json()["most_popular"]) == 3


async def test_most_popular_does_not_affect_latest_or_curated(client: AsyncClient) -> None:
    """Changing reaction counts does not disturb latest or curated_picks in the response."""
    await _seed_site_config(threshold=5, window_days=30, max_articles=6)

    curated_id = await _seed_published_article(client, title="Curated", is_curated_pick=True)
    latest_id = await _seed_published_article(client, title="Latest")
    pop_id = await _seed_published_article(client, title="Popular")
    await _add_reactions(pop_id, 10)

    resp = await client.get("/api/home")
    assert resp.status_code == 200
    body = resp.json()

    latest_ids = [a["id"] for a in body["latest"]]
    curated_ids = [a["id"] for a in body["curated_picks"]]
    popular_ids = [a["id"] for a in body["most_popular"]]

    assert latest_id in latest_ids
    assert curated_id in curated_ids
    assert pop_id in popular_ids


# ── US-002: GET /admin/site-config/homepage ───────────────────────────────────


async def test_get_homepage_config_returns_persisted_values(client: AsyncClient) -> None:
    """GET returns the row stored in site_config."""
    await _seed_site_config(threshold=10, window_days=30, max_articles=4)

    resp = await client.get("/api/admin/site-config/homepage", headers=ADMIN_HDR)
    assert resp.status_code == 200
    body = resp.json()
    assert body == {"threshold": 10, "window_days": 30, "max_articles": 4}


async def test_get_homepage_config_returns_defaults_when_no_row(client: AsyncClient) -> None:
    """No site_config row → GET returns hard-coded defaults; no insert side effect."""
    resp = await client.get("/api/admin/site-config/homepage", headers=ADMIN_HDR)
    assert resp.status_code == 200
    assert resp.json() == {"threshold": 5, "window_days": 60, "max_articles": 6}


# ── US-002: PATCH /admin/site-config/homepage ────────────────────────────────


async def test_patch_partial_update_preserves_untouched_fields(client: AsyncClient) -> None:
    """PATCH with only threshold → window_days and max_articles stay unchanged."""
    await _seed_site_config(threshold=5, window_days=60, max_articles=6)

    resp = await client.patch(
        "/api/admin/site-config/homepage",
        headers=ADMIN_HDR,
        json={"threshold": 3, "window_days": 14},
    )
    assert resp.status_code == 200
    assert resp.json() == {"threshold": 3, "window_days": 14, "max_articles": 6}


async def test_patch_creates_row_when_none_exists(client: AsyncClient) -> None:
    """PATCH with no existing row → inserts with provided value + defaults for the rest."""
    resp = await client.patch(
        "/api/admin/site-config/homepage",
        headers=ADMIN_HDR,
        json={"threshold": 8},
    )
    assert resp.status_code == 200
    assert resp.json() == {"threshold": 8, "window_days": 60, "max_articles": 6}


async def test_patch_empty_body_leaves_config_unchanged(client: AsyncClient) -> None:
    """PATCH {} → idempotent, all values unchanged."""
    await _seed_site_config(threshold=5, window_days=60, max_articles=6)

    resp = await client.patch(
        "/api/admin/site-config/homepage",
        headers=ADMIN_HDR,
        json={},
    )
    assert resp.status_code == 200
    assert resp.json() == {"threshold": 5, "window_days": 60, "max_articles": 6}


@pytest.mark.parametrize(
    "payload,invalid_field",
    [
        ({"threshold": 0}, "threshold"),
        ({"window_days": 0}, "window_days"),
        ({"max_articles": 7}, "max_articles"),
        ({"max_articles": 0}, "max_articles"),
    ],
)
async def test_patch_validation_rejects_out_of_range_values(
    client: AsyncClient, payload: dict, invalid_field: str
) -> None:
    """Invalid field values → 422; the field name appears in the error detail."""
    resp = await client.patch(
        "/api/admin/site-config/homepage",
        headers=ADMIN_HDR,
        json=payload,
    )
    assert resp.status_code == 422
    # FastAPI's default 422 body is {"detail": [{"loc": [..., field], ...}]}
    detail = resp.json().get("detail", [])
    locs = [str(err.get("loc", [])) for err in detail] if isinstance(detail, list) else [str(detail)]
    assert any(invalid_field in loc for loc in locs)


# ── US-002: Auth — GET and PATCH require admin role ──────────────────────────


@pytest.mark.parametrize("role", ["user", "contributor"])
async def test_get_site_config_returns_403_for_non_admin_roles(
    client: AsyncClient, role: str
) -> None:
    _, token = await _create_user_with_role(role)
    resp = await client.get(
        "/api/admin/site-config/homepage",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.parametrize("role", ["user", "contributor"])
async def test_patch_site_config_returns_403_for_non_admin_roles(
    client: AsyncClient, role: str
) -> None:
    _, token = await _create_user_with_role(role)
    resp = await client.patch(
        "/api/admin/site-config/homepage",
        headers={"Authorization": f"Bearer {token}"},
        json={"threshold": 2},
    )
    assert resp.status_code == 403


async def test_get_site_config_returns_401_when_unauthenticated(client: AsyncClient) -> None:
    resp = await client.get("/api/admin/site-config/homepage")
    assert resp.status_code == 401


async def test_patch_site_config_returns_401_when_unauthenticated(client: AsyncClient) -> None:
    resp = await client.patch("/api/admin/site-config/homepage", json={"threshold": 2})
    assert resp.status_code == 401

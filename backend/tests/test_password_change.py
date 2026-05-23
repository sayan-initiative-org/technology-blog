from __future__ import annotations

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

_PW = "FirstPassword123!"
_NEW_PW = "NewPassword456!"
_SAME_PW = _PW


async def _signup_admin(client: AsyncClient, pw: str = _PW) -> dict:
    resp = await client.post(
        "/api/auth/signup",
        json={"name": "Admin", "email": "admin@example.com", "password": pw},
    )
    assert resp.status_code == 201
    return resp.json()


# ── Admin update-password ─────────────────────────────────────────────────────

async def test_admin_update_password_happy_path(client: AsyncClient) -> None:
    body = await _signup_admin(client)
    token = body["token"]

    resp = await client.post(
        "/api/auth/update-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": _PW, "new_password": _NEW_PW},
    )
    assert resp.status_code == 200
    new_token = resp.json()["token"]
    assert new_token != token

    # New token works on /me
    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"})
    assert me.status_code == 200


async def test_admin_update_password_old_token_rejected(client: AsyncClient) -> None:
    body = await _signup_admin(client)
    old_token = body["token"]

    await client.post(
        "/api/auth/update-password",
        headers={"Authorization": f"Bearer {old_token}"},
        json={"current_password": _PW, "new_password": _NEW_PW},
    )

    # Old token must now be rejected (token_version bumped)
    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {old_token}"})
    assert me.status_code == 401


async def test_admin_update_password_wrong_current_returns_400(client: AsyncClient) -> None:
    body = await _signup_admin(client)
    token = body["token"]

    resp = await client.post(
        "/api/auth/update-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": "WrongPassword!", "new_password": _NEW_PW},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "wrong_password"


async def test_admin_update_password_same_password_returns_400(client: AsyncClient) -> None:
    body = await _signup_admin(client)
    token = body["token"]

    resp = await client.post(
        "/api/auth/update-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": _PW, "new_password": _SAME_PW},
    )
    assert resp.status_code == 400
    assert resp.json()["detail"]["code"] == "same_password"


async def test_admin_update_password_requires_auth(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/auth/update-password",
        json={"current_password": _PW, "new_password": _NEW_PW},
    )
    assert resp.status_code == 401


async def test_regular_user_cannot_update_password_via_admin_endpoint(client: AsyncClient) -> None:
    # First signup is admin
    await _signup_admin(client)
    # Second signup is user
    user_resp = await client.post(
        "/api/auth/signup",
        json={"name": "Bob", "email": "bob@example.com", "password": _PW},
    )
    user_token = user_resp.json()["token"]

    resp = await client.post(
        "/api/auth/update-password",
        headers={"Authorization": f"Bearer {user_token}"},
        json={"current_password": _PW, "new_password": _NEW_PW},
    )
    assert resp.status_code == 403


# ── Token version invalidation integrity ─────────────────────────────────────

async def test_token_version_increments_on_password_change(client: AsyncClient) -> None:
    body = await _signup_admin(client)
    token = body["token"]

    # Single password change — verify original token is immediately invalidated.
    change1 = await client.post(
        "/api/auth/update-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": _PW, "new_password": _NEW_PW},
    )
    assert change1.status_code == 200
    new_token = change1.json()["token"]
    assert new_token != token

    # Original token must be rejected; new token must still work.
    stale = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert stale.status_code == 401

    valid = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_token}"})
    assert valid.status_code == 200

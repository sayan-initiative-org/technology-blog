from __future__ import annotations
from uuid import UUID

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _signup(client: AsyncClient, name: str, email: str, password: str = "supersecret123"):
    return await client.post(
        "/api/auth/signup",
        json={"name": name, "email": email, "password": password},
    )


async def test_signup_first_user_becomes_admin(client: AsyncClient) -> None:
    resp = await _signup(client, "Alice", "alice@example.com")
    assert resp.status_code == 201, resp.text
    body = resp.json()

    assert "token" in body and isinstance(body["token"], str) and body["token"]
    user = body["user"]
    assert user["email"] == "alice@example.com"
    assert user["name"] == "Alice"
    assert user["role"] == "admin"  # bootstrap admin
    assert isinstance(user["id"], UUID or str)


async def test_second_signup_is_regular_user(client: AsyncClient) -> None:
    await _signup(client, "Alice", "alice@example.com")
    resp = await _signup(client, "Bob", "bob@example.com")
    assert resp.status_code == 201, resp.text
    assert resp.json()["user"]["role"] == "user"


async def test_signup_duplicate_email_returns_409(client: AsyncClient) -> None:
    await _signup(client, "Alice", "alice@example.com")
    resp = await _signup(client, "Alice2", "alice@example.com")
    assert resp.status_code == 409
    detail = resp.json()["detail"]
    assert detail["code"] == "email_exists"


async def test_login_happy_path_and_me_endpoint(client: AsyncClient) -> None:
    await _signup(client, "Alice", "alice@example.com", password="supersecret123")

    resp = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "supersecret123"},
    )
    assert resp.status_code == 200, resp.text
    token = resp.json()["token"]
    assert token

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"
    assert me.json()["role"] == "admin"


async def test_login_bad_password_returns_401(client: AsyncClient) -> None:
    await _signup(client, "Alice", "alice@example.com", password="supersecret123")

    resp = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "wrongpassword"},
    )
    assert resp.status_code == 401
    assert resp.json()["detail"]["code"] == "invalid_credentials"


async def test_login_unknown_email_returns_401(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "whatever123"},
    )
    assert resp.status_code == 401


async def test_me_without_token_returns_401(client: AsyncClient) -> None:
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


async def test_me_with_garbage_token_returns_401(client: AsyncClient) -> None:
    resp = await client.get(
        "/api/auth/me", headers={"Authorization": "Bearer not-a-real-jwt"}
    )
    assert resp.status_code == 401


async def test_logout_returns_success_and_requires_token(client: AsyncClient) -> None:
    await _signup(client, "Alice", "alice@example.com")
    login = await client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "supersecret123"},
    )
    token = login.json()["token"]

    out = await client.post(
        "/api/auth/logout", headers={"Authorization": f"Bearer {token}"}
    )
    assert out.status_code == 200
    assert out.json() == {"success": True}

    # Without a token the endpoint must reject the call.
    resp = await client.post("/api/auth/logout")
    assert resp.status_code == 401


async def test_admin_endpoint_with_non_admin_user_returns_403(client: AsyncClient) -> None:
    # First user is admin
    await _signup(client, "Alice", "alice@example.com")
    # Second user is a regular user
    bob_signup = await _signup(client, "Bob", "bob@example.com")
    bob_token = bob_signup.json()["token"]

    resp = await client.get(
        "/api/admin/articles", headers={"Authorization": f"Bearer {bob_token}"}
    )
    assert resp.status_code == 403
    assert resp.json()["detail"]["code"] == "forbidden"


async def test_admin_endpoint_with_admin_user_token_succeeds(client: AsyncClient) -> None:
    signup = await _signup(client, "Alice", "alice@example.com")
    admin_token = signup.json()["token"]

    resp = await client.get(
        "/api/admin/articles", headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_admin_endpoint_with_legacy_static_token_still_works(client: AsyncClient) -> None:
    # Legacy ADMIN_TOKEN env var is the transition shim. It must still grant
    # access even when no admin user exists.
    resp = await client.get(
        "/api/admin/articles",
        headers={"Authorization": "Bearer test-legacy-admin-token"},
    )
    assert resp.status_code == 200


async def test_admin_endpoint_without_token_returns_401(client: AsyncClient) -> None:
    resp = await client.get("/api/admin/articles")
    assert resp.status_code == 401

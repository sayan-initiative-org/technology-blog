from __future__ import annotations

import os
import tempfile
from collections.abc import AsyncGenerator

# Configure environment BEFORE importing the application — pydantic-settings
# reads these on import, and the SQLAlchemy engine is constructed at module
# import time as well.
_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{_TMP_DB.name}")
os.environ.setdefault("ADMIN_TOKEN", "test-legacy-admin-token")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-do-not-use-in-prod")
os.environ.setdefault("CORS_ORIGINS", '["http://testserver"]')
os.environ.setdefault("SUPER_ADMIN_EMAIL", "ci-admin@example.com")
os.environ.setdefault("SUPER_ADMIN_PASSWORD", "ci-test-password-not-for-prod")
# No GitHub token in tests, so the publish-triggered rebuild only logs a skip;
# zero debounce keeps that background task from outliving the test loop.
os.environ.setdefault("GITHUB_DEPLOY_TOKEN", "")
os.environ.setdefault("FRONTEND_REBUILD_DEBOUNCE_SECONDS", "0")

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def anyio_backend() -> str:
    return "asyncio"


@pytest_asyncio.fixture(autouse=True)
async def _reset_db() -> AsyncGenerator[None, None]:
    """
    Drop and recreate every table before each test so signup-bootstrap and
    user-uniqueness assertions hold independently per test.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest_asyncio.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

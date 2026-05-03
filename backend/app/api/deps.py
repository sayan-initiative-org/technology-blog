from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.extraction import ExtractionService, LocalExtractionService
from app.core.search import MeilisearchClient, meilisearch_client

# Re-export DB dependency so routers only import from deps
get_db = get_db


async def get_extraction_service() -> ExtractionService:
    return LocalExtractionService()


def get_search_client() -> MeilisearchClient:
    return meilisearch_client

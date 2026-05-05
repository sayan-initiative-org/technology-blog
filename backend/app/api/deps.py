from __future__ import annotations

from app.core.database import get_db
from app.core.extraction import ExtractionService, LocalExtractionService

# Re-export DB dependency so routers only import from deps
get_db = get_db


async def get_extraction_service() -> ExtractionService:
    return LocalExtractionService()

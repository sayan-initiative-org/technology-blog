from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.article import HomePageResponse
from app.services import article_service

router = APIRouter(tags=["home"])


@router.get(
    "/home",
    response_model=HomePageResponse,
    summary="Home page sections",
    description=(
        "Returns three article lists for the home page: the 5 most recent published articles, "
        "the 5 most popular by reaction count, and up to 5 curated picks."
    ),
)
async def get_home(db: AsyncSession = Depends(get_db)) -> HomePageResponse:
    return await article_service.get_home_sections(db)

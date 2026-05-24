from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.dependencies import require_admin
from app.schemas.site_config import HomepageConfigPatchSchema, HomepageConfigSchema
from app.services import site_config_service
from app.services.exceptions import ValidationError

router = APIRouter(tags=["admin-site-config"])


@router.get(
    "/site-config/homepage",
    response_model=HomepageConfigSchema,
    summary="Get Most Popular section config",
    dependencies=[Depends(require_admin)],
)
async def get_homepage_config(db: AsyncSession = Depends(get_db)) -> HomepageConfigSchema:
    config = await site_config_service.get_homepage_config(db)
    return HomepageConfigSchema(
        threshold=config.threshold,
        window_days=config.window_days,
        max_articles=config.max_articles,
    )


@router.patch(
    "/site-config/homepage",
    response_model=HomepageConfigSchema,
    summary="Update Most Popular section config",
    dependencies=[Depends(require_admin)],
)
async def update_homepage_config(
    payload: HomepageConfigPatchSchema,
    db: AsyncSession = Depends(get_db),
) -> HomepageConfigSchema:
    try:
        config = await site_config_service.update_homepage_config(
            db,
            threshold=payload.threshold,
            window_days=payload.window_days,
            max_articles=payload.max_articles,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "validation_error", "message": str(exc)},
        )
    await db.commit()
    return HomepageConfigSchema(
        threshold=config.threshold,
        window_days=config.window_days,
        max_articles=config.max_articles,
    )

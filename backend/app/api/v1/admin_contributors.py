from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status

logger = logging.getLogger(__name__)
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.security import generate_temp_password, hash_password
from app.dao import contributor_application_dao, user_dao
from app.dao.article_dao import get_contributor_articles
from app.dao.article_dao import save as save_article
from app.dependencies import require_super_admin
from app.models.user import User
from app.services.frontend_rebuild import schedule_frontend_rebuild

router = APIRouter(tags=["admin-contributors"])

_TEMP_PASSWORD_TTL_HOURS = 72


class ApplicationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    bio: str
    reason: str
    links: str
    sample_url: str | None
    status: str
    approved_at: datetime | None
    rejected_at: datetime | None
    created_at: datetime


class ApproveResponse(BaseModel):
    message: str
    temp_password: str
    user_id: str


class RejectResponse(BaseModel):
    message: str


@router.get(
    "/contributor-applications",
    response_model=list[ApplicationSchema],
    summary="List pending contributor applications (super-admin)",
    description="Returns all applications in 'pending' status, oldest first.",
    dependencies=[Depends(require_super_admin)],
)
async def list_applications(
    db: AsyncSession = Depends(get_db),
) -> list[ApplicationSchema]:
    apps = await contributor_application_dao.get_pending_applications(db)
    return [ApplicationSchema.model_validate(a) for a in apps]


@router.get(
    "/contributor-applications/{app_id}",
    response_model=ApplicationSchema,
    summary="Get a single contributor application (super-admin)",
    dependencies=[Depends(require_super_admin)],
)
async def get_application(
    app_id: str,
    db: AsyncSession = Depends(get_db),
) -> ApplicationSchema:
    app = await contributor_application_dao.get_by_id(db, app_id)
    if app is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Application not found"},
        )
    return ApplicationSchema.model_validate(app)


@router.post(
    "/contributor-applications/{app_id}/approve",
    response_model=ApproveResponse,
    summary="Approve a contributor application (super-admin)",
    description=(
        "Marks the application as approved, provisions a contributor account, "
        "generates a single-use temp password (72h TTL), and returns it once. "
        "The super-admin shares it out-of-band. Never logged."
    ),
    dependencies=[Depends(require_super_admin)],
)
async def approve_application(
    app_id: str,
    db: AsyncSession = Depends(get_db),
) -> ApproveResponse:
    app = await contributor_application_dao.get_by_id(db, app_id)
    if app is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Application not found"},
        )
    if app.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "already_actioned", "message": f"Application is already '{app.status}'"},
        )

    # Check if a contributor account already exists for this email
    existing_user = await user_dao.get_by_email(db, app.email)
    if existing_user is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "user_exists", "message": "An account already exists for this email"},
        )

    plain_temp = generate_temp_password()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=_TEMP_PASSWORD_TTL_HOURS)

    user = await user_dao.create(
        db,
        email=app.email,
        name=app.name,
        password_hash=hash_password(plain_temp),
        role="contributor",
        must_change_password=True,
        temp_password_expires_at=expires_at,
    )

    await contributor_application_dao.approve(db, app)
    await db.commit()

    logger.info("Contributor application approved: app_id=%s user_id=%s email=%s", app_id, user.id, app.email)
    return ApproveResponse(
        message="Contributor account created. Share the temp_password out-of-band.",
        temp_password=plain_temp,
        user_id=user.id,
    )


@router.post(
    "/contributor-applications/{app_id}/reject",
    response_model=RejectResponse,
    summary="Reject a contributor application (super-admin)",
    description="Marks the application as rejected. The applicant may reapply after 60 days.",
    dependencies=[Depends(require_super_admin)],
)
async def reject_application(
    app_id: str,
    db: AsyncSession = Depends(get_db),
) -> RejectResponse:
    app = await contributor_application_dao.get_by_id(db, app_id)
    if app is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Application not found"},
        )
    if app.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "already_actioned", "message": f"Application is already '{app.status}'"},
        )

    await contributor_application_dao.reject(db, app)
    await db.commit()

    logger.info("Contributor application rejected: app_id=%s email=%s", app_id, app.email)
    return RejectResponse(message="Application rejected.")


@router.post(
    "/contributor-applications/{app_id}/regenerate-password",
    response_model=ApproveResponse,
    summary="Regenerate temp password for a contributor (super-admin)",
    description=(
        "Issues a new temp password (72h TTL) for an existing contributor who "
        "hasn't completed first-login. Use if the original was missed or expired."
    ),
    dependencies=[Depends(require_super_admin)],
)
async def regenerate_temp_password(
    app_id: str,
    db: AsyncSession = Depends(get_db),
) -> ApproveResponse:
    app = await contributor_application_dao.get_by_id(db, app_id)
    if app is None or app.status != "approved":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Approved application not found"},
        )

    user = await user_dao.get_by_email(db, app.email)
    if user is None or user.role != "contributor":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Contributor account not found"},
        )

    plain_temp = generate_temp_password()
    expires_at = datetime.now(timezone.utc) + timedelta(hours=_TEMP_PASSWORD_TTL_HOURS)

    await user_dao.update_password(
        db,
        user,
        password_hash=hash_password(plain_temp),
        must_change_password=True,
        temp_password_expires_at=expires_at,
    )
    await db.commit()

    logger.info("Temp password regenerated: app_id=%s user_id=%s", app_id, user.id)
    return ApproveResponse(
        message="New temp password generated. Share out-of-band.",
        temp_password=plain_temp,
        user_id=user.id,
    )


class ContributorUserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    name: str
    role: str
    must_change_password: bool
    created_at: datetime


@router.get(
    "/contributors",
    response_model=list[ContributorUserSchema],
    summary="List contributor accounts (super-admin)",
    dependencies=[Depends(require_super_admin)],
)
async def list_contributors(
    db: AsyncSession = Depends(get_db),
) -> list[ContributorUserSchema]:
    from sqlalchemy import select
    from app.models.user import User as UserModel
    result = await db.execute(
        select(UserModel).where(UserModel.role == "contributor").order_by(UserModel.created_at.desc())
    )
    users = result.scalars().all()
    return [ContributorUserSchema.model_validate(u) for u in users]


@router.delete(
    "/contributors/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a contributor account (super-admin)",
    description=(
        "Synchronously unpublishes all of the contributor's published articles "
        "(sets status back to 'draft') then deletes the user. Irreversible."
    ),
    dependencies=[Depends(require_super_admin)],
)
async def delete_contributor(
    user_id: str,
    db: AsyncSession = Depends(get_db),
) -> None:
    user = await user_dao.get_by_id(db, user_id)
    if user is None or user.role != "contributor":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Contributor not found"},
        )

    articles = await get_contributor_articles(db, user_id)
    unpublished = 0
    for article in articles:
        if article.status == "published":
            article.status = "draft"
            article.published_at = None
            await save_article(db, article)
            unpublished += 1

    await db.delete(user)
    await db.commit()
    logger.info("Contributor deleted: user_id=%s unpublished_articles=%d", user_id, unpublished)
    if unpublished:
        schedule_frontend_rebuild(f"deleted contributor {user_id}")

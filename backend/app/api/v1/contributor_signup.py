from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status

logger = logging.getLogger(__name__)
from pydantic import BaseModel, EmailStr, Field, StringConstraints
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Annotated

from app.api.deps import get_db
from app.core.rate_limit import limiter
from app.dao import contributor_application_dao

router = APIRouter(tags=["contributor-signup"])

_COOLDOWN_DAYS = 60


class ContributorSignupRequest(BaseModel):
    name: Annotated[str, StringConstraints(min_length=2, max_length=100, strip_whitespace=True)]
    email: EmailStr
    bio: Annotated[str, StringConstraints(min_length=50, max_length=500, strip_whitespace=True)]
    reason: Annotated[str, StringConstraints(min_length=50, max_length=1000, strip_whitespace=True)]
    links: list[Annotated[str, Field(max_length=2048)]] = Field(default_factory=list, max_length=3)
    sample_url: Annotated[str, Field(max_length=2048)] | None = None


class ContributorSignupResponse(BaseModel):
    status: str
    message: str


@router.post(
    "/contributor-signup",
    response_model=ContributorSignupResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a contributor application",
    description=(
        "Public endpoint — no auth required. Rate-limited to 5 submissions per IP per hour. "
        "Rejected applicants must wait 60 days before reapplying with the same email."
    ),
    responses={
        201: {"description": "Application submitted"},
        409: {"description": "Pending application already exists or cooldown active"},
        429: {"description": "Rate limit exceeded"},
    },
)
@limiter.limit("5/hour")
async def submit_contributor_signup(
    request: Request,
    payload: ContributorSignupRequest,
    db: AsyncSession = Depends(get_db),
) -> ContributorSignupResponse:
    normalized_email = payload.email.strip().lower()

    existing = await contributor_application_dao.get_by_email(db, normalized_email)
    if existing is not None:
        if existing.status == "pending":
            logger.warning("Signup rejected: application already pending email=%s", normalized_email)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "application_pending",
                    "message": "An application for this email is already under review",
                },
            )
        if existing.status == "rejected" and existing.rejected_at is not None:
            cooldown_ends = existing.rejected_at + timedelta(days=_COOLDOWN_DAYS)
            if datetime.now(timezone.utc) < cooldown_ends:
                logger.warning("Signup rejected: cooldown active email=%s until=%s", normalized_email, cooldown_ends.date().isoformat())
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={
                        "code": "cooldown_active",
                        "message": f"You may reapply after {cooldown_ends.date().isoformat()}",
                    },
                )
        if existing.status == "approved":
            logger.warning("Signup rejected: already approved email=%s", normalized_email)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "already_approved",
                    "message": "An account already exists for this email",
                },
            )

    await contributor_application_dao.create(
        db,
        name=payload.name,
        email=normalized_email,
        bio=payload.bio,
        reason=payload.reason,
        links=json.dumps(payload.links),
        sample_url=payload.sample_url,
    )
    await db.commit()
    logger.info("Contributor application submitted: email=%s", normalized_email)

    return ContributorSignupResponse(
        status="submitted",
        message="Your application has been received. The editor will review it shortly.",
    )

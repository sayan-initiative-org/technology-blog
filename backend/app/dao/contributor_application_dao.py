from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contributor_application import ContributorApplication


async def get_by_id(db: AsyncSession, app_id: str) -> ContributorApplication | None:
    result = await db.execute(
        select(ContributorApplication).where(ContributorApplication.id == app_id)
    )
    return result.scalar_one_or_none()


async def get_by_email(db: AsyncSession, email: str) -> ContributorApplication | None:
    """Return the most-recent application for this email (any status)."""
    result = await db.execute(
        select(ContributorApplication)
        .where(ContributorApplication.email == email)
        .order_by(ContributorApplication.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def get_pending_applications(db: AsyncSession) -> list[ContributorApplication]:
    result = await db.execute(
        select(ContributorApplication)
        .where(ContributorApplication.status == "pending")
        .order_by(ContributorApplication.created_at.desc())
    )
    return list(result.scalars().all())


async def count_by_ip_since(db: AsyncSession, ip: str, since: datetime) -> int:
    """Count applications from a given IP after a timestamp (for rate-limiting)."""
    # IP is stored in the links field as a workaround — we track via a separate
    # mechanism. This DAO function is a placeholder; actual IP rate-limiting
    # is handled by slowapi in the router.
    return 0


async def create(
    db: AsyncSession,
    *,
    name: str,
    email: str,
    bio: str,
    reason: str,
    links: str,
    sample_url: str | None,
) -> ContributorApplication:
    app = ContributorApplication(
        name=name,
        email=email,
        bio=bio,
        reason=reason,
        links=links,
        sample_url=sample_url,
    )
    db.add(app)
    await db.flush()
    await db.refresh(app)
    return app


async def approve(db: AsyncSession, application: ContributorApplication) -> ContributorApplication:
    application.status = "approved"
    application.approved_at = datetime.now(timezone.utc)
    await db.flush()
    return application


async def reject(db: AsyncSession, application: ContributorApplication) -> ContributorApplication:
    application.status = "rejected"
    application.rejected_at = datetime.now(timezone.utc)
    await db.flush()
    return application

from __future__ import annotations

import asyncio
import logging
import os
import uuid
from pathlib import Path

import anyio

from app.core.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# R2 client — skipped entirely in DEV_MODE; built once at module load otherwise
# ---------------------------------------------------------------------------

_R2_ACCOUNT_ID = os.getenv("R2_ACCOUNT_ID", "")
_R2_ACCESS_KEY_ID = os.getenv("R2_ACCESS_KEY_ID", "")
_R2_SECRET_ACCESS_KEY = os.getenv("R2_SECRET_ACCESS_KEY", "")
_R2_BUCKET_NAME = os.getenv("R2_BUCKET_NAME", "")
_R2_PUBLIC_URL = os.getenv("R2_PUBLIC_URL", "").rstrip("/")

_USE_R2 = (
    not settings.dev_mode
    and all([_R2_ACCOUNT_ID, _R2_ACCESS_KEY_ID, _R2_SECRET_ACCESS_KEY, _R2_BUCKET_NAME])
)

if _USE_R2:
    import boto3

    _s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{_R2_ACCOUNT_ID}.r2.cloudflarestorage.com",
        aws_access_key_id=_R2_ACCESS_KEY_ID,
        aws_secret_access_key=_R2_SECRET_ACCESS_KEY,
        region_name="auto",
    )
else:
    if not settings.dev_mode:
        logger.warning(
            "R2 env vars not configured (R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, "
            "R2_SECRET_ACCESS_KEY, R2_BUCKET_NAME). Falling back to local disk storage."
        )
    else:
        logger.debug("DEV_MODE: using local disk storage, R2 disabled.")
    _s3 = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Local-disk fallback helpers (unchanged behaviour for local dev)
# ---------------------------------------------------------------------------

def _local_uploads_dir() -> Path:
    # Use settings.uploads_dir so the value is always sourced from .env via
    # pydantic-settings, not from os.environ which pydantic-settings does not
    # populate when loading from an env file.
    p = Path(settings.uploads_dir)
    p.mkdir(parents=True, exist_ok=True)
    return p


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def save_upload(content: bytes, ext: str) -> Path:
    """
    Upload raw file bytes with a UUID filename.

    When R2 is configured: uploads to R2 and returns a Path whose string
    value is the R2 object key (e.g. "uploads/<uuid>.pdf"). Callers that
    store source_file_path will persist the key, which delete_upload can
    later resolve back to an R2 delete.

    When R2 is not configured: writes to local disk and returns the full
    path, matching the previous behaviour exactly.
    """
    key = f"uploads/{uuid.uuid4()}{ext}"

    if _USE_R2:
        await asyncio.to_thread(
            _s3.put_object,
            Bucket=_R2_BUCKET_NAME,
            Key=key,
            Body=content,
        )
        logger.debug("Uploaded %s to R2 bucket %s.", key, _R2_BUCKET_NAME)
        return Path(key)

    # Local fallback
    dest = _local_uploads_dir() / Path(key).name
    async with await anyio.open_file(dest, "wb") as f:
        await f.write(content)
    return dest


async def delete_upload(path: str | Path) -> None:
    """
    Delete an uploaded file by path or R2 key.

    When R2 is configured: treats path as an R2 object key (or derives the
    key from a full path ending in the filename) and issues a DeleteObject.

    When R2 is not configured: unlinks the local file, matching the
    previous behaviour exactly.
    """
    if _USE_R2:
        # Normalise: accept either "uploads/<uuid>.pdf" or a full Path
        key = str(path)
        if not key.startswith("uploads/"):
            # Caller may have stored an absolute local path from before the
            # R2 migration; extract just the filename and construct the key.
            key = f"uploads/{Path(path).name}"
        try:
            await asyncio.to_thread(
                _s3.delete_object,
                Bucket=_R2_BUCKET_NAME,
                Key=key,
            )
            logger.debug("Deleted %s from R2 bucket %s.", key, _R2_BUCKET_NAME)
        except Exception:
            logger.exception("Failed to delete R2 object %s — continuing.", key)
        return

    # Local fallback
    local_path = Path(path)
    try:
        await anyio.to_thread.run_sync(lambda: local_path.unlink(missing_ok=True))
    except Exception:
        pass  # Best-effort deletion


def public_url(path: str | Path) -> str | None:
    """
    Return a public URL for a stored object, or None if R2 is not configured
    or R2_PUBLIC_URL is unset.

    Callers that need to serve file links to the frontend can use this helper.
    """
    if not (_USE_R2 and _R2_PUBLIC_URL):
        return None
    key = str(path)
    if not key.startswith("uploads/"):
        key = f"uploads/{Path(path).name}"
    return f"{_R2_PUBLIC_URL}/{key}"

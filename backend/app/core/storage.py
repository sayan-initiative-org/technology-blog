from __future__ import annotations

import uuid
from pathlib import Path

import anyio

from app.core.config import settings


def _get_uploads_dir() -> Path:
    # Resolve relative to project root (parent of backend/)
    if settings.uploads_dir.startswith('/'):
        # Absolute path: use as-is
        p = Path(settings.uploads_dir)
    else:
        # Relative path: resolve from project root
        # __file__ is backend/app/core/storage.py, so go up 4 levels to project root
        project_root = Path(__file__).parent.parent.parent.parent
        p = (project_root / settings.uploads_dir).resolve()
    
    p.mkdir(parents=True, exist_ok=True)
    return p


async def save_upload(content: bytes, extension: str) -> Path:
    """
    Save raw file bytes to the uploads directory with a UUID filename.
    Returns the full path of the saved file.
    """
    uploads_dir = _get_uploads_dir()
    filename = f"{uuid.uuid4()}{extension}"
    dest = uploads_dir / filename

    async with await anyio.open_file(dest, "wb") as f:
        await f.write(content)

    return dest


async def delete_upload(file_path: str | Path) -> None:
    """Delete an uploaded file from disk if it exists."""
    path = Path(file_path)
    try:
        await anyio.to_thread.run_sync(lambda: path.unlink(missing_ok=True))
    except Exception:
        pass  # Best-effort deletion; caller decides whether to surface errors

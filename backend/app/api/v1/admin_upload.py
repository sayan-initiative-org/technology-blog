from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_extraction_service
from app.core.extraction import ExtractionService
from app.dependencies import require_admin
from app.services import upload_service
from app.services.exceptions import ExtractionFailed, InvalidFile

router = APIRouter(tags=["admin"])
logger = logging.getLogger(__name__)

_MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md"}


@router.post(
    "/upload",
    summary="Upload a PDF, DOCX, or Markdown file to create a draft article",
    description=(
        "Accepts a .pdf, .docx, or .md file upload (max 25 MB). "
        "Validates extension, size, and magic bytes/encoding. "
        "Extracts title and text, creates a draft Article record, and returns the draft ID."
    ),
    dependencies=[Depends(require_admin)],
)
async def upload_file(
    file: UploadFile,
    db: AsyncSession = Depends(get_db),
    extraction_service: ExtractionService = Depends(get_extraction_service),
) -> dict:  # type: ignore[type-arg]
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_file", "message": "No filename provided"},
        )

    original_filename = file.filename
    ext = Path(original_filename).suffix.lower()

    # Extension check
    if ext not in _ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_extension", "message": "Only .pdf, .docx, and .md files are accepted"},
        )

    # Read content for size check
    content = await file.read()

    # Size check
    if len(content) > _MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "file_too_large", "message": "File must be under 25 MB"},
        )

    try:
        draft_id = await upload_service.process_upload(
            db, content, ext, original_filename, extraction_service
        )
    except InvalidFile as exc:
        logger.warning("Invalid file rejected: filename=%s code=%s", original_filename, exc.code)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": exc.code, "message": exc.message},
        )
    except ExtractionFailed:
        logger.error("Extraction failed for upload: filename=%s", original_filename)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "extraction_failed", "message": "Could not extract content from file"},
        )

    logger.info("Upload succeeded: filename=%s draft_id=%s", original_filename, draft_id)
    return {"draft_id": draft_id}

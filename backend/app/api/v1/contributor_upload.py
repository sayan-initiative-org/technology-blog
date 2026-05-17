from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_extraction_service
from app.core.extraction import ExtractionService
from app.dependencies import require_contributor
from app.models.article import Article
from app.models.user import User
from app.services import upload_service
from app.services.exceptions import ExtractionFailed, InvalidFile

router = APIRouter(tags=["contributor"])
logger = logging.getLogger(__name__)

_TEMPLATES_DIR = Path(__file__).parent.parent.parent.parent / "templates"

_FORMAT_MAP = {
    "md": ("article-template.md", "text/markdown", "article-template.md"),
    "docx": (
        "article-template.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "article-template.docx",
    ),
    "pdf": ("article-template.pdf", "application/pdf", "article-template.pdf"),
}

_MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md"}


@router.get(
    "/contributor/templates/{format}",
    summary="Download an article template (contributor)",
    description="Returns a downloadable template file in the requested format (md, docx, pdf).",
    dependencies=[Depends(require_contributor)],
)
async def download_template(format: str) -> FileResponse:
    """
    Serve the article template file for contributor use.

    - **format**: one of `md`, `docx`, `pdf`

    Returns 400 if the format is unrecognised, 404 if the template file is
    missing from the server filesystem.
    """
    entry = _FORMAT_MAP.get(format)
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "invalid_format", "message": "Format must be one of: md, docx, pdf"},
        )
    filename, media_type, download_name = entry
    file_path = _TEMPLATES_DIR / filename
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "not_found", "message": "Template file not found"},
        )
    return FileResponse(path=file_path, media_type=media_type, filename=download_name)


@router.post(
    "/contributor/upload",
    summary="Upload a PDF, DOCX, or Markdown file to create a contributor draft",
    description=(
        "Accepts a .pdf, .docx, or .md file upload (max 25 MB). "
        "Validates extension, size, and magic bytes/encoding. "
        "Extracts title and text, creates a draft Article record owned by the "
        "authenticated contributor, and returns the draft ID."
    ),
)
async def upload_file(
    file: UploadFile,
    current_user: User = Depends(require_contributor),
    db: AsyncSession = Depends(get_db),
    extraction_service: ExtractionService = Depends(get_extraction_service),
) -> dict:  # type: ignore[type-arg]
    """
    Upload an article draft as a contributor.

    - **file**: `.pdf`, `.docx`, or `.md` — max 25 MB
    - Requires a valid contributor JWT in the `Authorization: Bearer <token>` header.
    - The created draft's `author_id` is set to the authenticated contributor's user ID.

    Returns `{"draft_id": "<uuid>"}` on success.
    """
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
        logger.warning(
            "Invalid file rejected: filename=%s code=%s user_id=%s",
            original_filename, exc.code, current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": exc.code, "message": exc.message},
        )
    except ExtractionFailed:
        logger.error(
            "Extraction failed for contributor upload: filename=%s user_id=%s",
            original_filename, current_user.id,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "extraction_failed", "message": "Could not extract content from file"},
        )

    # Stamp author_id on the newly created draft
    article = await db.get(Article, draft_id)
    if article is not None:
        article.author_id = current_user.id
        await db.commit()

    logger.info(
        "Contributor upload succeeded: filename=%s draft_id=%s user_id=%s",
        original_filename, draft_id, current_user.id,
    )
    return {"draft_id": draft_id}

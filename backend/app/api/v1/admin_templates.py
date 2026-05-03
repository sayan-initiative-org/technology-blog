from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.dependencies import require_admin

router = APIRouter(tags=["admin"])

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


@router.get(
    "/templates/{format}",
    summary="Download an article template (admin)",
    description="Returns a downloadable template file in the requested format (md, docx, pdf).",
    dependencies=[Depends(require_admin)],
)
async def download_template(format: str) -> FileResponse:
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

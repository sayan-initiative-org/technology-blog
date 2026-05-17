from __future__ import annotations

import json
import logging
import re
import unicodedata
from pathlib import Path
import mistune
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.extraction import ExtractionService
from app.core.storage import delete_upload, save_upload
from app.dao import article_dao
from app.models.article import Article
from app.services.exceptions import ExtractionFailed, InvalidFile

logger = logging.getLogger(__name__)

_MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
_ALLOWED_EXTENSIONS = {".pdf", ".docx", ".md"}

# Magic bytes
_PDF_MAGIC = b"%PDF"
_DOCX_MAGIC = b"PK\x03\x04"  # ZIP/DOCX


def _slugify(text: str) -> str:
    """Convert a string to a URL-safe slug."""
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = text.strip("-")
    return text or "untitled"


def _paragraphs_to_tiptap(title: str, paragraphs: list[str]) -> str:
    content: list[dict] = [
        {"type": "heading", "attrs": {"level": 1}, "content": [{"type": "text", "text": title}]}
    ]
    for para in paragraphs:
        if para.strip():
            content.append({"type": "paragraph", "content": [{"type": "text", "text": para}]})
    return json.dumps({"type": "doc", "content": content})


def _inline_tokens_to_tiptap(tokens: list[dict]) -> list[dict]:
    nodes: list[dict] = []
    for token in tokens:
        typ = token.get("type")
        if typ in ("text", "raw_html"):
            nodes.append({"type": "text", "text": token.get("raw", "")})
        elif typ == "softline":
            nodes.append({"type": "text", "text": " "})
        elif typ == "codespan":
            nodes.append({"type": "text", "marks": [{"type": "code"}], "text": token.get("raw", "")})
        elif typ in ("strong", "emphasis"):
            mark = "bold" if typ == "strong" else "italic"
            children = _inline_tokens_to_tiptap(token.get("children", []))
            for child in children:
                child.setdefault("marks", []).append({"type": mark})
            nodes.extend(children)
        elif typ == "link":
            href = token.get("attrs", {}).get("url", "")
            children = _inline_tokens_to_tiptap(token.get("children", []))
            for child in children:
                child.setdefault("marks", []).append({"type": "link", "attrs": {"href": href}})
            nodes.extend(children)
        else:
            raw = token.get("raw", "")
            if raw:
                nodes.append({"type": "text", "text": raw})
    return nodes


def _block_tokens_to_tiptap(tokens: list[dict]) -> list[dict]:
    nodes: list[dict] = []
    for token in tokens:
        typ = token.get("type")
        if typ == "heading":
            level = token.get("attrs", {}).get("level", 2)
            children = _inline_tokens_to_tiptap(token.get("children", []))
            if children:
                nodes.append({"type": "heading", "attrs": {"level": level}, "content": children})
        elif typ in ("paragraph", "block_text"):
            children = _inline_tokens_to_tiptap(token.get("children", []))
            if children:
                nodes.append({"type": "paragraph", "content": children})
        elif typ == "list":
            is_ordered = token.get("attrs", {}).get("ordered", False)
            list_type = "orderedList" if is_ordered else "bulletList"
            items: list[dict] = []
            for item in token.get("children", []):
                # list_item children are block-level (block_text, paragraph, nested list)
                item_content = _block_tokens_to_tiptap(item.get("children", []))
                if item_content:
                    items.append({"type": "listItem", "content": item_content})
            if items:
                nodes.append({"type": list_type, "content": items})
        elif typ == "block_code":
            nodes.append({
                "type": "codeBlock",
                "attrs": {"language": token.get("attrs", {}).get("info") or None},
                "content": [{"type": "text", "text": token.get("raw", "")}],
            })
        elif typ == "block_quote":
            inner = _block_tokens_to_tiptap(token.get("children", []))
            if inner:
                nodes.append({"type": "blockquote", "content": inner})
        elif typ == "table":
            # mistune table AST: children = [table_head, table_body]
            # table_head.children = [table_cell, ...] (head=True)
            # table_body.children = [table_row, ...], table_row.children = [table_cell, ...]
            table_parts = token.get("children", [])
            head_part = next((p for p in table_parts if p.get("type") == "table_head"), None)
            body_part = next((p for p in table_parts if p.get("type") == "table_body"), None)

            table_rows: list[dict] = []

            if head_part:
                header_row: dict = {
                    "type": "tableRow",
                    "content": [
                        {
                            "type": "tableHeader",
                            "attrs": {"colspan": 1, "rowspan": 1, "colwidth": None},
                            "content": [{"type": "paragraph", "content": _inline_tokens_to_tiptap(cell.get("children", []))}],
                        }
                        for cell in head_part.get("children", [])
                    ],
                }
                table_rows.append(header_row)

            if body_part:
                for row_token in body_part.get("children", []):
                    cells = row_token.get("children", [])
                    table_rows.append({
                        "type": "tableRow",
                        "content": [
                            {
                                "type": "tableCell",
                                "attrs": {"colspan": 1, "rowspan": 1, "colwidth": None},
                                "content": [{"type": "paragraph", "content": _inline_tokens_to_tiptap(cell.get("children", []))}],
                            }
                            for cell in cells
                        ],
                    })

            if table_rows:
                nodes.append({"type": "table", "content": table_rows})
        elif typ in ("blank_line", "thematic_break"):
            pass
        else:
            raw = token.get("raw", "").strip()
            if raw:
                nodes.append({"type": "paragraph", "content": [{"type": "text", "text": raw}]})
    return nodes


def _markdown_to_tiptap(markdown_text: str) -> str:
    """Parse markdown into a TipTap-compatible doc JSON string."""
    md = mistune.create_markdown(renderer=None, plugins=["table"])  # returns token AST
    tokens = md(markdown_text)
    content = _block_tokens_to_tiptap(tokens or [])
    if not content:
        content = [{"type": "paragraph"}]
    return json.dumps({"type": "doc", "content": content})


async def _ensure_unique_slug(db: AsyncSession, base_slug: str) -> str:
    candidate = base_slug
    counter = 1
    while True:
        exists = await article_dao.check_slug_exists(db, candidate)
        if not exists:
            return candidate
        candidate = f"{base_slug}-{counter}"
        counter += 1


async def process_upload(
    db: AsyncSession,
    content: bytes,
    ext: str,
    original_filename: str,
    extraction_service: ExtractionService,
) -> int:
    """
    Validates magic bytes, saves file, extracts content, creates a draft Article.
    Returns the new draft article ID.
    Raises InvalidFile or ExtractionFailed on error.
    """
    logger.info("Processing upload: filename=%s ext=%s size=%d", original_filename, ext, len(content))

    # Magic bytes check
    if ext == ".pdf" and not content.startswith(_PDF_MAGIC):
        logger.warning("Magic bytes mismatch for PDF: filename=%s", original_filename)
        raise InvalidFile(code="invalid_format", message="Invalid file format")
    if ext == ".docx" and not content.startswith(_DOCX_MAGIC):
        logger.warning("Magic bytes mismatch for DOCX: filename=%s", original_filename)
        raise InvalidFile(code="invalid_format", message="Invalid file format")
    if ext == ".md":
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            logger.warning("UTF-8 decode failure for markdown: filename=%s", original_filename)
            raise InvalidFile(code="invalid_format", message="Invalid markdown file encoding")

    # Save to uploads directory with UUID filename
    saved_path = await save_upload(content, ext)
    logger.debug("Saved upload: path=%s", saved_path)

    # Extract content via ExtractionService
    try:
        extracted = await extraction_service.extract(saved_path, original_filename)
    except Exception as exc:
        logger.exception("Extraction failed: filename=%s path=%s", original_filename, saved_path)
        await delete_upload(saved_path)
        raise ExtractionFailed("Could not extract content from file") from exc

    # Derive title: extracted title or fallback to original filename stem
    title = extracted.title or Path(original_filename).stem

    base_slug = _slugify(title)
    slug = await _ensure_unique_slug(db, base_slug)

    if extracted.raw_markdown is not None:
        body_json = _markdown_to_tiptap(extracted.raw_markdown)
    else:
        body_json = _paragraphs_to_tiptap(title, extracted.body_paragraphs)

    article = Article(
        slug=slug,
        title=title,
        summary=None,
        body_json=body_json,
        status="draft",
        source_filename=original_filename,
        source_file_path=str(saved_path),
    )
    await article_dao.save(db, article)

    return article.id

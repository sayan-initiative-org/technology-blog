from __future__ import annotations

import json
import logging
import re
import tempfile
from pathlib import Path
import mistune

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.extraction import ExtractionService
from app.dao import article_dao
from app.models.article import Article
from app.services.exceptions import ExtractionFailed, InvalidFile

logger = logging.getLogger(__name__)


def _slugify(title: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", title.lower())
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug[:80] or "article"


async def _ensure_unique_slug(db: AsyncSession, base: str) -> str:
    slug = base
    suffix = 1
    while await article_dao.check_slug_exists(db, slug):
        slug = f"{base}-{suffix}"
        suffix += 1
    return slug


_PDF_MAGIC = b"%PDF"
_DOCX_MAGIC = b"PK\x03\x04"  # ZIP/DOCX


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
    md = mistune.create_markdown(renderer=None, plugins=["table"])  # returns token AST
    tokens = md(markdown_text)
    content = _block_tokens_to_tiptap(tokens or [])
    if not content:
        content = [{"type": "paragraph"}]
    return json.dumps({"type": "doc", "content": content})


async def process_upload(
    db: AsyncSession,
    content: bytes,
    ext: str,
    original_filename: str,
    extraction_service: ExtractionService,
    author_id: str | None = None,
) -> dict[str, str]:
    """
    Validates magic bytes, extracts content from an in-memory temp file, creates a
    draft Article record in the DB, and returns ``{"draft_id": "<uuid>"}``.
    Raises InvalidFile or ExtractionFailed on error.
    """
    logger.info("Processing upload: filename=%s ext=%s size=%d", original_filename, ext, len(content))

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

    with tempfile.NamedTemporaryFile(suffix=ext, delete=True) as tmp:
        tmp.write(content)
        tmp.flush()
        tmp_path = Path(tmp.name)
        try:
            extracted = await extraction_service.extract(tmp_path, original_filename)
        except Exception as exc:
            logger.exception("Extraction failed: filename=%s", original_filename)
            raise ExtractionFailed("Could not extract content from file") from exc

    title = extracted.title or Path(original_filename).stem

    if extracted.raw_markdown is not None:
        body_json = _markdown_to_tiptap(extracted.raw_markdown)
    else:
        body_json = _paragraphs_to_tiptap(title, extracted.body_paragraphs)

    base_slug = _slugify(title)
    slug = await _ensure_unique_slug(db, base_slug)

    article = Article(
        slug=slug,
        title=title,
        body_json=body_json,
        status="draft",
        author_id=author_id,
    )
    db.add(article)
    await db.flush()
    await db.refresh(article)
    await db.commit()

    logger.info("Draft article created: id=%s slug=%s", article.id, article.slug)
    return {"draft_id": str(article.id)}

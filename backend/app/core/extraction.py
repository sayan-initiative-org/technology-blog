from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

import anyio


@dataclass
class ExtractedDocument:
    title: str | None  # first h1/heading or None
    body_text: str  # plain text of full body
    body_paragraphs: list[str] = field(default_factory=list)  # ordered paragraph strings
    raw_markdown: str | None = None  # preserved only for .md uploads
    raw_html: str | None = None  # preserved only for .html/.htm uploads


class ExtractionService(ABC):
    @abstractmethod
    async def extract(self, file_path: Path, original_filename: str) -> ExtractedDocument:
        ...


class LocalExtractionService(ExtractionService):
    async def extract(self, file_path: Path, original_filename: str) -> ExtractedDocument:
        ext = file_path.suffix.lower()
        if ext == ".docx":
            return await anyio.to_thread.run_sync(
                lambda: self._extract_docx(file_path)
            )
        elif ext == ".pdf":
            return await anyio.to_thread.run_sync(
                lambda: self._extract_pdf(file_path)
            )
        elif ext == ".md":
            return await anyio.to_thread.run_sync(
                lambda: self._extract_markdown(file_path)
            )
        elif ext in (".html", ".htm"):
            return await anyio.to_thread.run_sync(
                lambda: self._extract_html(file_path)
            )
        else:
            raise ValueError(f"Unsupported extension: {ext}")

    def _extract_docx(self, path: Path) -> ExtractedDocument:
        from docx import Document  # type: ignore[import-untyped]
        from docx.oxml.ns import qn  # type: ignore[import-untyped]

        doc = Document(str(path))
        title: str | None = None
        paragraphs: list[str] = []

        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            # Check for heading style to extract title
            style_name = para.style.name if para.style else ""
            if title is None and ("heading 1" in style_name.lower() or style_name.lower() == "title"):
                title = text
            paragraphs.append(text)

        body_text = "\n".join(paragraphs)
        return ExtractedDocument(title=title, body_text=body_text, body_paragraphs=paragraphs)

    def _extract_pdf(self, path: Path) -> ExtractedDocument:
        from pypdf import PdfReader  # type: ignore[import-untyped]

        reader = PdfReader(str(path))
        paragraphs: list[str] = []
        title: str | None = None

        # Try metadata title first
        if reader.metadata and reader.metadata.title:
            title = reader.metadata.title.strip() or None

        for page in reader.pages:
            text = page.extract_text() or ""
            for line in text.splitlines():
                line = line.strip()
                if line:
                    paragraphs.append(line)

        # Fallback: use first paragraph as title if no metadata title
        if title is None and paragraphs:
            title = paragraphs[0]

        body_text = "\n".join(paragraphs)
        return ExtractedDocument(title=title, body_text=body_text, body_paragraphs=paragraphs)

    def _extract_markdown(self, path: Path) -> ExtractedDocument:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        # Strip YAML frontmatter (--- ... ---) if present
        body = content
        if content.startswith("---"):
            end = content.find("\n---", 3)
            if end != -1:
                body = content[end + 4:].lstrip("\n")

        # Extract first H1 as title
        title: str | None = None
        for line in body.splitlines():
            stripped = line.strip()
            if stripped.startswith("# "):
                title = stripped[2:].strip()
                break

        body_text = body.strip()
        return ExtractedDocument(
            title=title,
            body_text=body_text,
            body_paragraphs=[],
            raw_markdown=body,
        )

    def _extract_html(self, path: Path) -> ExtractedDocument:
        from app.core.html_parser import parse_html, text_blocks

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        doc = parse_html(content)
        h1 = doc.find("h1")
        title_el = doc.find("title")
        title = (h1.text().strip() if h1 else "") or (title_el.text().strip() if title_el else "") or None

        paragraphs = text_blocks(doc)
        return ExtractedDocument(
            title=title,
            body_text="\n".join(paragraphs),
            body_paragraphs=paragraphs,
            raw_html=content,
        )

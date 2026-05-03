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

        lines = content.splitlines()
        title: str | None = None
        paragraphs: list[str] = []
        current_paragraph: list[str] = []

        for line in lines:
            stripped = line.strip()

            # Extract first H1 as title
            if title is None and stripped.startswith("# "):
                title = stripped[2:].strip()
                continue

            # Skip heading lines from body
            if stripped.startswith("#"):
                continue

            # Collect non-empty lines into paragraphs
            if stripped:
                current_paragraph.append(stripped)
            elif current_paragraph:
                # Empty line: flush current paragraph
                paragraphs.append(" ".join(current_paragraph))
                current_paragraph = []

        # Flush any remaining paragraph
        if current_paragraph:
            paragraphs.append(" ".join(current_paragraph))

        body_text = "\n".join(paragraphs)
        return ExtractedDocument(title=title, body_text=body_text, body_paragraphs=paragraphs)

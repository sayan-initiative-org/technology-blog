from __future__ import annotations

import json
import logging
import re
import tempfile
import textwrap
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

import html5lib
import mistune

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.extraction import ExtractionService
from app.core.html_parser import Element, body_of, parse_html
from app.dao import article_dao
from app.models.article import Article
from app.services.exceptions import ExtractionFailed, InvalidFile

logger = logging.getLogger(__name__)


def _slugify(title: str) -> str:
    slug = re.sub(r"[^\w\s-]", "", title.lower())
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug[:80] or "article"


_SEO_SUMMARY_TARGET = 155

_STOPWORDS = {
    "a", "about", "after", "again", "all", "also", "an", "and", "any", "are",
    "as", "at", "be", "because", "been", "being", "but", "by", "can", "could",
    "did", "do", "does", "doing", "down", "during", "each", "few", "for",
    "from", "further", "had", "has", "have", "having", "he", "her", "here",
    "hers", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its",
    "just", "more", "most", "no", "nor", "not", "of", "off", "on", "once",
    "only", "or", "other", "our", "out", "over", "own", "same", "she",
    "should", "so", "some", "such", "than", "that", "the", "their", "them",
    "then", "there", "these", "they", "this", "those", "through", "to",
    "too", "under", "until", "up", "very", "was", "we", "were", "what",
    "when", "where", "which", "while", "who", "whom", "why", "will", "with",
    "would", "you", "your",
}


_MD_SYNTAX = re.compile(r"^#{1,6}\s+|[*_`>#-]|\[[^\]]*\]\([^)]*\)")
# Fenced ```mermaid blocks are diagram source, not prose: keep them out of SEO text.
_MERMAID_FENCE = re.compile(
    r"^[ \t]*(`{3,}|~{3,})[ \t]*mermaid\b.*?^[ \t]*\1[ \t]*$", re.MULTILINE | re.DOTALL
)


def _plain_text_body(paragraphs: list[str], body_text: str, title: str) -> str:
    """
    docx/pdf extraction populates body_paragraphs; markdown extraction leaves it
    empty and only sets body_text (raw markdown), so fall back to stripping
    markdown syntax line-by-line when paragraphs aren't available.
    """
    if paragraphs:
        lines = paragraphs
    else:
        prose = _MERMAID_FENCE.sub("", body_text)
        lines = [_MD_SYNTAX.sub("", line).strip() for line in prose.splitlines()]

    body = " ".join(line.strip() for line in lines if line.strip() and line.strip() != title)
    return re.sub(r"\s+", " ", body).strip()


def _generate_seo_summary(title: str, paragraphs: list[str], body_text: str) -> str | None:
    """
    Builds a ~155-char meta description from the first substantive paragraph(s)
    of extracted body text. Returns None if there's no usable text — the editor
    fills it in manually in that case, same as before this existed.
    """
    body = _plain_text_body(paragraphs, body_text, title)
    if not body:
        return None

    if len(body) <= _SEO_SUMMARY_TARGET:
        return body

    truncated = body[:_SEO_SUMMARY_TARGET]
    last_space = truncated.rfind(" ")
    if last_space > 0:
        truncated = truncated[:last_space]
    return f"{truncated.rstrip('.,;:')}…"


def _generate_seo_tags(title: str, paragraphs: list[str], body_text: str, limit: int = 5) -> list[str]:
    """
    Heuristic keyword extraction: lowercase word-frequency over the body text,
    skipping stopwords and short tokens. A starting point for the editor to
    refine, not a final tag set.
    """
    body = _plain_text_body(paragraphs, body_text, title)
    words = re.findall(r"[a-zA-Z][a-zA-Z-]{2,}", f"{title} {body}".lower())

    counts: dict[str, int] = {}
    for word in words:
        if word in _STOPWORDS:
            continue
        counts[word] = counts.get(word, 0) + 1

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [word for word, _ in ranked[:limit]]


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


def _add_mark(node: dict, mark: dict) -> None:
    # TipTap's code mark excludes every other mark: a text node carrying code plus
    # a link/bold/italic fails the editor's schema and the whole document is
    # discarded. Code wins, as on the HTML path.
    marks = node.setdefault("marks", [])
    if not any(m["type"] == "code" for m in marks):
        marks.append(mark)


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
                _add_mark(child, {"type": mark})
            nodes.extend(children)
        elif typ == "link":
            # Same scheme allow-list as HTML uploads: a javascript:/data: link
            # keeps its text but loses the link.
            href = _safe_url(token.get("attrs", {}).get("url", ""), _SAFE_HREF_SCHEMES)
            children = _inline_tokens_to_tiptap(token.get("children", []))
            if href:
                for child in children:
                    _add_mark(child, {"type": "link", "attrs": {"href": href}})
            nodes.extend(children)
        else:
            raw = token.get("raw", "")
            if raw:
                nodes.append({"type": "text", "text": raw})
    # Empty text nodes (e.g. a blank table cell) are invalid in the editor schema.
    return [n for n in nodes if n["type"] != "text" or n["text"]]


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


# ---------------------------------------------------------------------------
# HTML → TipTap
#
# Uploaded HTML is never stored or rendered as HTML. It is mapped onto the same
# TipTap node set the Markdown path produces; anything outside that set
# (scripts, styles, event handlers, unknown attributes) cannot be represented
# and is dropped. Link/image URLs are additionally scheme-checked.
# ---------------------------------------------------------------------------

_URL_SCHEME = re.compile(r"^([a-z][a-z0-9+.\-]*):")
_SAFE_HREF_SCHEMES = {"http", "https", "mailto"}
_SAFE_SRC_SCHEMES = {"http", "https"}


def _safe_url(url: str, allowed_schemes: set[str]) -> str | None:
    # Browsers ignore ASCII whitespace/control chars inside schemes ("java\tscript:").
    compact = "".join(ch for ch in url if ord(ch) > 0x20).lower()
    if not compact:
        return None
    match = _URL_SCHEME.match(compact)
    if match and match.group(1) not in allowed_schemes:
        return None
    return url.strip()


_CONTAINER_TAGS = {
    "html", "body", "#root", "div", "section", "article", "main", "header",
    "footer", "aside", "nav", "figure", "figcaption", "details", "summary",
    "center", "p", "address", "dl", "dt", "dd",
}
_SKIP_TAGS = {"head", "title", "meta", "link", "base", "colgroup", "col", "caption"}
_BOLD_TAGS = {"strong", "b"}
_ITALIC_TAGS = {"em", "i", "cite"}
_CODE_TAGS = {"code", "kbd", "samp", "tt"}
_STRIKE_TAGS = {"s", "del", "strike"}
_BLOCK_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "blockquote", "pre",
    "table", "hr", "img",
} | _CONTAINER_TAGS


def _html_inline(children: list, marks: list[dict]) -> list[dict]:
    nodes: list[dict] = []
    for child in children:
        if isinstance(child, str):
            text = re.sub(r"\s+", " ", child)
            if text:
                node: dict = {"type": "text", "text": text}
                if marks:
                    node["marks"] = [dict(m) for m in marks]
                nodes.append(node)
            continue
        tag = child.tag
        if tag in _SKIP_TAGS or tag == "img":
            continue
        if tag == "br":
            nodes.append({"type": "hardBreak"})
            continue
        if tag in _CODE_TAGS:
            # TipTap's code mark excludes all other marks.
            nodes.extend(_html_inline(child.children, [{"type": "code"}]))
            continue
        extra: dict | None = None
        if tag in _BOLD_TAGS:
            extra = {"type": "bold"}
        elif tag in _ITALIC_TAGS:
            extra = {"type": "italic"}
        elif tag in _STRIKE_TAGS:
            extra = {"type": "strike"}
        elif tag == "a":
            href = _safe_url(child.attrs.get("href", ""), _SAFE_HREF_SCHEMES)
            if href:
                extra = {"type": "link", "attrs": {"href": href}}
        inner_marks = marks
        if extra and not any(m["type"] == "code" for m in marks):
            inner_marks = [m for m in marks if m["type"] != extra["type"]] + [extra]
        nodes.extend(_html_inline(child.children, inner_marks))
    return nodes


def _trim_inline(nodes: list[dict]) -> list[dict]:
    """Strip edge whitespace and drop empty text nodes (TipTap rejects them)."""
    while nodes and nodes[0]["type"] == "hardBreak":
        nodes.pop(0)
    while nodes and nodes[-1]["type"] == "hardBreak":
        nodes.pop()
    if nodes and nodes[0]["type"] == "text":
        nodes[0]["text"] = nodes[0]["text"].lstrip()
    if nodes and nodes[-1]["type"] == "text":
        nodes[-1]["text"] = nodes[-1]["text"].rstrip()
    return [n for n in nodes if n["type"] != "text" or n["text"]]


def _code_language(pre: Element) -> str | None:
    classes = list(pre.classes())
    for child in pre.children:
        if isinstance(child, Element) and child.tag == "code":
            classes += child.classes()
    for cls in classes:
        if cls == "mermaid":
            return "mermaid"
        if cls.startswith(("language-", "lang-")):
            return cls.split("-", 1)[1] or None
    return None


# --- Mermaid in HTML --------------------------------------------------------

def _is_mermaid(el: Element) -> bool:
    classes = el.classes()
    return "mermaid" in classes or "language-mermaid" in classes


def _mermaid_source(el: Element) -> str:
    """
    Diagram source as Mermaid itself would read it from the page: text with
    ``<br>`` kept as markup (Mermaid supports it in labels), then dedented,
    since HTML authors usually indent the source inside its container.
    """
    def walk(children: list) -> str:
        parts: list[str] = []
        for child in children:
            if isinstance(child, str):
                parts.append(child)
            elif child.tag == "br":
                parts.append("<br/>")
            elif child.tag != "svg":
                parts.append(walk(child.children))
        return "".join(parts)

    return textwrap.dedent(walk(el.children)).strip()


def _find_svg(el: Element) -> Element | None:
    for child in el.children:
        if isinstance(child, Element):
            if child.tag == "svg":
                return child
            found = _find_svg(child)
            if found is not None:
                return found
    return None


# --- Rendered diagram SVGs ---------------------------------------------------
#
# HTML exported by Typora/Obsidian/VS Code contains diagrams already rendered
# to <svg>, with no Mermaid source left. They are kept as an <img> with an SVG
# data URI: browsers never run scripts or load external resources for SVG shown
# through <img>, which is the security boundary. The stripping below is defence
# in depth. html5lib turns the HTML-serialised SVG (lowercased names, <br>,
# &nbsp;) into a well-formed XML tree, which an SVG image requires.

_SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", _SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
ET.register_namespace("html", "http://www.w3.org/1999/xhtml")

_MAX_SVG_CHARS = 2 * 1024 * 1024
_SVG_DROPPED = {"script", "iframe", "object", "embed", "audio", "video", "frame", "frameset"}


_SVG_TITLE = re.compile(r"<title[\s>]", re.IGNORECASE)


def _view_box_size(view_box: str) -> tuple[float, float] | None:
    parts = view_box.replace(",", " ").split()
    try:
        return (float(parts[2]), float(parts[3])) if len(parts) == 4 else None
    except ValueError:
        return None


def _is_diagram_svg(svg: Element) -> bool:
    """Diagrams and charts are kept; icons and decoration are dropped."""
    if svg.attrs.get("aria-hidden", "").lower() == "true":
        return False
    if "mermaid" in svg.attrs.get("id", "").lower() or "aria-roledescription" in svg.attrs:
        return True
    # A hand-made or generated chart: labelled for screen readers and chart-sized.
    labelled = (
        svg.attrs.get("role") == "img"
        or "aria-label" in svg.attrs
        or "aria-labelledby" in svg.attrs
        or bool(_SVG_TITLE.search(svg.raw or ""))
    )
    size = _view_box_size(svg.attrs.get("viewbox", ""))
    return labelled and size is not None and size[0] >= 100 and size[1] >= 50


# Charts written straight into a page usually take their colours, strokes and
# fonts from the page's stylesheet (classes, CSS variables). An SVG shown as an
# <img> cannot see that stylesheet, so it is copied into the SVG. CSS cannot run
# code, and an SVG image never loads external resources, so @import/url() are
# inert; @import is removed anyway.
_STYLE_BLOCK = re.compile(r"<style\b[^>]*>(.*?)</style\s*>", re.IGNORECASE | re.DOTALL)
_CSS_IMPORT = re.compile(r"@import\b[^;]*;?", re.IGNORECASE)
_MAX_PAGE_CSS_CHARS = 200 * 1024


def _page_css(html_text: str) -> str:
    css = "\n".join(m.group(1) for m in _STYLE_BLOCK.finditer(html_text))
    css = _CSS_IMPORT.sub("", css)
    return css if len(css) <= _MAX_PAGE_CSS_CHARS else ""


def _attach_page_css(el: Element, css: str) -> None:
    """Insert the page's CSS as the first child of every captured <svg>."""
    for child in el.children:
        if not isinstance(child, Element):
            continue
        if child.tag == "svg" and child.raw:
            open_end = child.raw.find(">") + 1
            child.raw = f"{child.raw[:open_end]}<style>{css}</style>{child.raw[open_end:]}"
        else:
            _attach_page_css(child, css)


_XMLNS_ATTR = "{http://www.w3.org/2000/xmlns/}"


def _clean_svg_attrs(el: ET.Element) -> None:
    for key in list(el.attrib):
        local = key.rsplit("}", 1)[-1].lower()
        if (
            # html5lib keeps xmlns/xmlns:xlink as attributes in the reserved
            # xmlns namespace; serialising those yields invalid XML (browsers
            # then refuse the image). ElementTree writes the declarations itself.
            key.startswith(_XMLNS_ATTR)
            or local.startswith("on")
            or (local == "href" and not el.attrib[key].strip().startswith("#"))
        ):
            del el.attrib[key]


def _sanitize_svg_tree(parent: ET.Element) -> None:
    for el in list(parent):
        if not isinstance(el.tag, str):  # comments / processing instructions
            parent.remove(el)
            continue
        if el.tag.rsplit("}", 1)[-1].lower() in _SVG_DROPPED:
            parent.remove(el)
            continue
        _clean_svg_attrs(el)
        _sanitize_svg_tree(el)


def _svg_image_node(raw: str) -> dict | None:
    if len(raw) > _MAX_SVG_CHARS:
        logger.warning("Skipping oversized diagram SVG: %d chars", len(raw))
        return None
    try:
        fragment = html5lib.parseFragment(raw, treebuilder="etree", namespaceHTMLElements=True)
        svg = next((c for c in fragment if c.tag == f"{{{_SVG_NS}}}svg"), None)
        if svg is None:
            return None
        _clean_svg_attrs(svg)
        _sanitize_svg_tree(svg)
        # Mermaid emits width="100%"; give the image an intrinsic size from the
        # viewBox so CSS can scale it down without blowing it up.
        view_box = svg.attrib.get("viewBox", "").replace(",", " ").split()
        if len(view_box) == 4 and not svg.attrib.get("width", "").replace(".", "").isdigit():
            svg.attrib["width"], svg.attrib["height"] = view_box[2], view_box[3]
        width, height = svg.attrib.get("width", ""), svg.attrib.get("height", "")
        # The image sits on a light panel in both themes, so resolve light-dark()
        # colours to light. Page CSS such as svg{width:100%} must not resize the
        # image's own canvas: pin it to its intrinsic size.
        style = [svg.attrib.get("style", "").rstrip("; "), "color-scheme:light"]
        if width.replace(".", "").isdigit() and height.replace(".", "").isdigit():
            style.append(f"width:{width}px;height:{height}px;min-width:0;max-width:none")
        svg.attrib["style"] = ";".join(s for s in style if s)
        title = svg.find(f"{{{_SVG_NS}}}title")
        alt = " ".join((title.text or "").split()) if title is not None else ""
        markup = ET.tostring(svg, encoding="unicode")
    except Exception:
        logger.warning("Could not convert diagram SVG", exc_info=True)
        return None
    return {
        "type": "image",
        "attrs": {"src": "data:image/svg+xml;charset=utf-8," + quote(markup, safe=""), "alt": alt or "Diagram"},
    }


def _table_rows(table: Element) -> list[Element]:
    rows: list[Element] = []
    for child in table.children:
        if isinstance(child, Element):
            if child.tag == "tr":
                rows.append(child)
            elif child.tag in ("thead", "tbody", "tfoot"):
                rows.extend(c for c in child.children if isinstance(c, Element) and c.tag == "tr")
    return rows


def _html_block(el: Element) -> list[dict]:
    tag = el.tag
    if tag == "svg":  # only reached for diagram SVGs (see _html_blocks)
        node = _svg_image_node(el.raw or "")
        return [node] if node else []
    if _is_mermaid(el) and tag != "pre":
        svg = _find_svg(el)
        if svg is not None:  # already rendered by an exporter
            node = _svg_image_node(svg.raw or "")
            return [node] if node else []
        source = _mermaid_source(el)
        if not source:
            return []
        return [{"type": "codeBlock", "attrs": {"language": "mermaid"},
                 "content": [{"type": "text", "text": source}]}]
    if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
        content = _trim_inline(_html_inline(el.children, []))
        if not content:
            return []
        return [{"type": "heading", "attrs": {"level": min(int(tag[1]), 3)}, "content": content}]
    if tag in ("ul", "ol"):
        items: list[dict] = []
        for li in el.children:
            if not isinstance(li, Element):
                continue
            item_content = _html_blocks(li.children if li.tag == "li" else [li])
            if not item_content:
                continue
            if item_content[0]["type"] != "paragraph":
                item_content.insert(0, {"type": "paragraph"})
            items.append({"type": "listItem", "content": item_content})
        if not items:
            return []
        return [{"type": "orderedList" if tag == "ol" else "bulletList", "content": items}]
    if tag == "blockquote":
        inner = _html_blocks(el.children)
        return [{"type": "blockquote", "content": inner}] if inner else []
    if tag == "pre":
        language = _code_language(el)
        text = _mermaid_source(el) if language == "mermaid" else el.text().strip("\n")
        node: dict = {"type": "codeBlock", "attrs": {"language": language}}
        if text:
            node["content"] = [{"type": "text", "text": text}]
        return [node]
    if tag == "table":
        rows: list[dict] = []
        for tr in _table_rows(el):
            cells = []
            for cell in tr.children:
                if not isinstance(cell, Element) or cell.tag not in ("td", "th"):
                    continue
                cells.append({
                    "type": "tableHeader" if cell.tag == "th" else "tableCell",
                    "attrs": {"colspan": 1, "rowspan": 1, "colwidth": None},
                    "content": _html_blocks(cell.children) or [{"type": "paragraph"}],
                })
            if cells:
                rows.append({"type": "tableRow", "content": cells})
        return [{"type": "table", "content": rows}] if rows else []
    if tag == "hr":
        return [{"type": "horizontalRule"}]
    if tag == "img":
        src = _safe_url(el.attrs.get("src", ""), _SAFE_SRC_SCHEMES)
        if not src:
            return []
        return [{"type": "image", "attrs": {"src": src, "alt": el.attrs.get("alt") or None}}]
    # Containers (div, section, p, …): recurse.
    return _html_blocks(el.children)


def _html_blocks(children: list) -> list[dict]:
    """Group inline runs into paragraphs; map block elements to TipTap blocks."""
    nodes: list[dict] = []
    run: list = []

    def flush() -> None:
        content = _trim_inline(_html_inline(run, []))
        if content:
            nodes.append({"type": "paragraph", "content": content})
        run.clear()

    for child in children:
        if isinstance(child, Element) and child.tag in _SKIP_TAGS:
            continue
        if isinstance(child, Element) and (
            child.tag in _BLOCK_TAGS
            # Diagram SVGs become images; other SVGs (icons) stay inline and are dropped.
            or (child.tag == "svg" and _is_diagram_svg(child))
        ):
            flush()
            nodes.extend(_html_block(child))
        else:
            run.append(child)
    flush()
    return nodes


def _html_to_tiptap(html_text: str) -> str:
    doc = parse_html(html_text)
    css = _page_css(html_text)
    if css:
        _attach_page_css(doc, css)
    content = _html_blocks(body_of(doc).children)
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
    if ext in (".html", ".htm"):
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            logger.warning("UTF-8 decode failure for HTML: filename=%s", original_filename)
            raise InvalidFile(code="invalid_format", message="Invalid HTML file encoding")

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
    elif extracted.raw_html is not None:
        body_json = _html_to_tiptap(extracted.raw_html)
    else:
        body_json = _paragraphs_to_tiptap(title, extracted.body_paragraphs)

    base_slug = _slugify(title)
    slug = await _ensure_unique_slug(db, base_slug)

    summary = _generate_seo_summary(title, extracted.body_paragraphs, extracted.body_text)
    tags = _generate_seo_tags(title, extracted.body_paragraphs, extracted.body_text)

    article = Article(
        slug=slug,
        title=title,
        summary=summary,
        body_json=body_json,
        tags=json.dumps(tags),
        status="draft",
        author_id=author_id,
    )
    db.add(article)
    await db.flush()
    await db.refresh(article)
    await db.commit()

    logger.info("Draft article created: id=%s slug=%s", article.id, article.slug)
    return {"draft_id": str(article.id)}

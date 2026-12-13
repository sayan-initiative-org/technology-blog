"""
Minimal, dependency-free HTML → element tree parser used by HTML uploads.

Security note: this tree is *never* re-serialised to HTML. It is only mapped to
TipTap JSON (see ``upload_service._html_to_tiptap``), which carries no
attributes beyond link ``href`` and image ``src``/``alt``. Dangerous elements
are dropped here together with their content so their text never leaks into
the article body.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from html.parser import HTMLParser

# Elements whose content is discarded entirely.
DROPPED_TAGS = frozenset({
    "script", "style", "iframe", "object", "embed", "noscript", "template",
    "math", "form", "frame", "frameset", "canvas", "audio", "video",
    "select", "textarea", "button", "applet",
})

VOID_TAGS = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
})

# Attributes kept on an <svg> to decide whether it is a diagram or an icon.
_SVG_ATTRS = frozenset({
    "id", "class", "aria-roledescription", "role", "aria-label", "aria-labelledby",
    "aria-hidden", "viewbox",
})

# Only these attributes are kept on the tree; everything else (on*, style, …)
# is discarded at parse time.
_KEPT_ATTRS = frozenset({"href", "src", "alt", "class"})

# Starting one of these closes an open <p> (HTML implicit-close rules, simplified).
_CLOSES_P = frozenset({
    "address", "article", "aside", "blockquote", "div", "dl", "fieldset",
    "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr",
    "main", "nav", "ol", "p", "pre", "section", "table", "ul",
})

# Text-bearing blocks used to build plain-text paragraphs for SEO extraction.
_TEXT_BLOCKS = frozenset({
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "pre", "td", "th",
    "dt", "dd", "figcaption", "blockquote",
})


@dataclass
class Element:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    children: list[Element | str] = field(default_factory=list)
    # Only set for <svg>: its original markup. SVG content is never parsed into
    # the text tree; callers decide whether to keep it (see upload_service).
    raw: str | None = None

    def text(self) -> str:
        return "".join(c if isinstance(c, str) else c.text() for c in self.children)

    def classes(self) -> list[str]:
        return self.attrs.get("class", "").split()

    def find(self, tag: str) -> Element | None:
        for child in self.children:
            if isinstance(child, Element):
                if child.tag == tag:
                    return child
                found = child.find(tag)
                if found is not None:
                    return found
        return None


class _TreeBuilder(HTMLParser):
    def __init__(self, content: str) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Element("#root")
        self._stack: list[Element] = [self.root]
        self._skip_depth = 0
        self._content = content
        self._line_starts = [0]
        for i, ch in enumerate(content):
            if ch == "\n":
                self._line_starts.append(i + 1)
        self._svg: Element | None = None
        self._svg_start = 0
        self._svg_depth = 0

    def _abs_pos(self) -> int:
        line, col = self.getpos()
        return self._line_starts[line - 1] + col

    def _close_until(self, tags: set[str], stop_at: set[str]) -> None:
        """Pop the innermost open element in ``tags`` unless a ``stop_at`` is hit first."""
        for i in range(len(self._stack) - 1, 0, -1):
            tag = self._stack[i].tag
            if tag in stop_at:
                return
            if tag in tags:
                del self._stack[i:]
                return

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._svg is not None:
            if tag == "svg":
                self._svg_depth += 1
            return
        if self._skip_depth:
            if tag not in VOID_TAGS:
                self._skip_depth += 1
            return
        if tag in DROPPED_TAGS:
            if tag not in VOID_TAGS:
                self._skip_depth = 1
            return

        if tag in _CLOSES_P:
            self._close_until({"p"}, stop_at={"td", "th", "li", "blockquote", "div"})
        if tag == "li":
            self._close_until({"li"}, stop_at={"ul", "ol"})
        elif tag in ("td", "th"):
            self._close_until({"td", "th"}, stop_at={"tr", "table"})
        elif tag == "tr":
            self._close_until({"tr"}, stop_at={"table"})

        if tag == "svg":
            # Keep the attributes needed to recognise diagram SVGs; capture the
            # markup on the matching end tag.
            svg_attrs = {k: v for k, v in attrs if k in _SVG_ATTRS and v}
            self._svg = Element("svg", svg_attrs)
            self._svg_start = self._abs_pos()
            self._svg_depth = 1
            self._stack[-1].children.append(self._svg)
            return

        kept = {k: v for k, v in attrs if k in _KEPT_ATTRS and v is not None}
        el = Element(tag, kept)
        self._stack[-1].children.append(el)
        if tag not in VOID_TAGS:
            self._stack.append(el)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._svg is not None:
            return  # self-closing element inside an SVG: part of the raw markup
        if tag == "svg":
            return  # empty <svg/>: nothing to keep
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS and not self._skip_depth and self._stack[-1].tag == tag:
            self._stack.pop()
        elif self._skip_depth and tag not in VOID_TAGS:
            self._skip_depth -= 1

    def handle_endtag(self, tag: str) -> None:
        if self._svg is not None:
            if tag == "svg":
                self._svg_depth -= 1
                if self._svg_depth == 0:
                    end = self._content.find(">", self._abs_pos()) + 1
                    self._svg.raw = self._content[self._svg_start:end]
                    self._svg = None
            return
        if self._skip_depth:
            if tag not in VOID_TAGS:
                self._skip_depth -= 1
            return
        for i in range(len(self._stack) - 1, 0, -1):
            if self._stack[i].tag == tag:
                del self._stack[i:]
                return
        # Stray end tag with no matching open element: ignore.

    def handle_data(self, data: str) -> None:
        if self._svg is not None or self._skip_depth or not data:
            return
        self._stack[-1].children.append(data)


def parse_html(content: str) -> Element:
    builder = _TreeBuilder(content)
    builder.feed(content)
    builder.close()
    return builder.root


def body_of(doc: Element) -> Element:
    """Return <body> if present, else the root (with <head> ignored by callers)."""
    return doc.find("body") or doc


def _is_diagram(el: Element) -> bool:
    """Mermaid source/rendered diagram containers: not prose, so not SEO text."""
    def mermaid(e: Element) -> bool:
        return bool({"mermaid", "language-mermaid"} & set(e.classes()))

    if el.tag == "svg" or mermaid(el):
        return True
    return el.tag == "pre" and any(
        isinstance(c, Element) and c.tag == "code" and mermaid(c) for c in el.children
    )


def text_blocks(doc: Element) -> list[str]:
    """Ordered, whitespace-collapsed plain-text blocks of the document body."""
    blocks: list[str] = []
    loose: list[str] = []

    def flush() -> None:
        text = " ".join("".join(loose).split())
        if text:
            blocks.append(text)
        loose.clear()

    def walk(el: Element) -> None:
        for child in el.children:
            if isinstance(child, str):
                loose.append(child)
            elif child.tag in ("head", "title"):
                continue
            elif _is_diagram(child):
                flush()
            elif child.tag in _TEXT_BLOCKS:
                flush()
                text = " ".join(child.text().split())
                if text:
                    blocks.append(text)
            elif child.tag in _CLOSES_P:
                flush()
                walk(child)
                flush()
            else:
                walk(child)

    walk(body_of(doc))
    flush()
    return blocks

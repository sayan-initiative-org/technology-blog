from __future__ import annotations

import json

import pytest
from httpx import AsyncClient

from app.core.database import AsyncSessionLocal
from app.core.extraction import LocalExtractionService
from app.dao import article_dao
from app.services import upload_service
from app.services.exceptions import InvalidFile

pytestmark = pytest.mark.asyncio

ADMIN_HDR = {"Authorization": "Bearer test-legacy-admin-token"}

_ARTICLE_HTML = """<!DOCTYPE html>
<html>
<head>
  <title>Page Title Fallback</title>
  <style>body { background: red; }</style>
  <script>alert('head')</script>
</head>
<body onload="alert('body')">
  <h1 style="color: red">Building Event-Driven Systems</h1>
  <p class="lead" onclick="alert('p')">Event-driven systems decouple producers
     and consumers using <strong>durable queues</strong>, <em>retries</em> and
     <a href="https://example.com/docs" onmouseover="alert(1)">clear contracts</a>.</p>
  <script>document.cookie = 'stolen'</script>
  <h4>Deep heading</h4>
  <ul><li>First point<li>Second <code>point</code></ul>
  <ol><li><p>Ordered one</p></li></ol>
  <blockquote><p>Quoted wisdom</p></blockquote>
  <table>
    <thead><tr><th>Broker</th><th>Model</th></tr></thead>
    <tbody><tr><td>Kafka</td><td>Log</td></tr></tbody>
  </table>
  <pre><code class="language-python">print("hi")</code></pre>
  <pre class="mermaid">graph TD; A-->B</pre>
  <pre><code class="language-mermaid">sequenceDiagram
  A->>B: hello</code></pre>
  <p><a href="javascript:alert(1)">bad link</a>
     <a href="java&#x09;script:alert(1)">obfuscated</a>
     <a href="/relative/path">relative</a></p>
  <img src="data:image/svg+xml;base64,PHN2Zz4=" alt="bad">
  <img src="https://example.com/ok.png" alt="good" onerror="alert(1)">
  <iframe src="https://evil.example"><p>iframe text</p></iframe>
  <svg><script>alert('svg')</script></svg>
</body>
</html>
"""


def _walk(node: dict):
    yield node
    for child in node.get("content", []):
        yield from _walk(child)


async def _upload(content: bytes, filename: str) -> dict:
    async with AsyncSessionLocal() as db:
        result = await upload_service.process_upload(
            db,
            content=content,
            ext="." + filename.rsplit(".", 1)[1],
            original_filename=filename,
            extraction_service=LocalExtractionService(),
        )
        article = await article_dao.get_by_id(db, result["draft_id"])
        assert article is not None
        return {"article": article, "doc": json.loads(article.body_json)}


async def test_html_upload_creates_structured_draft() -> None:
    out = await _upload(_ARTICLE_HTML.encode("utf-8"), "events.html")
    article, doc = out["article"], out["doc"]

    assert article.title == "Building Event-Driven Systems"
    assert article.status == "draft"
    assert article.summary and "Event-driven systems decouple" in article.summary

    nodes = list(_walk(doc))
    types = [n["type"] for n in nodes]
    for expected in ("heading", "paragraph", "bulletList", "orderedList", "listItem",
                     "blockquote", "table", "tableHeader", "tableCell", "codeBlock", "image"):
        assert expected in types, f"missing {expected} node"

    assert doc["content"][0] == {
        "type": "heading",
        "attrs": {"level": 1},
        "content": [{"type": "text", "text": "Building Event-Driven Systems"}],
    }
    # h4 is clamped to the renderer's max level (3)
    levels = [n["attrs"]["level"] for n in nodes if n["type"] == "heading"]
    assert max(levels) == 3

    bullet = next(n for n in nodes if n["type"] == "bulletList")
    assert len(bullet["content"]) == 2

    marks = [m for n in nodes for m in n.get("marks", [])]
    assert {"type": "bold"} in marks
    assert {"type": "italic"} in marks
    assert {"type": "code"} in marks
    assert {"type": "link", "attrs": {"href": "https://example.com/docs"}} in marks
    assert {"type": "link", "attrs": {"href": "/relative/path"}} in marks

    langs = [n["attrs"]["language"] for n in nodes if n["type"] == "codeBlock"]
    assert langs == ["python", "mermaid", "mermaid"]


async def test_html_upload_strips_scripts_handlers_and_unsafe_urls() -> None:
    out = await _upload(_ARTICLE_HTML.encode("utf-8"), "events.htm")
    raw = out["article"].body_json.lower()

    for forbidden in ("alert", "<script", "cookie", "onclick", "onload", "onerror",
                      "onmouseover", "style", "javascript", "data:image", "iframe",
                      "evil.example", "background"):
        assert forbidden not in raw, f"{forbidden!r} leaked into body_json"

    images = [n for n in _walk(out["doc"]) if n["type"] == "image"]
    assert images == [{"type": "image", "attrs": {"src": "https://example.com/ok.png", "alt": "good"}}]
    # Unsafe links keep their text but lose the link mark.
    texts = " ".join(n.get("text", "") for n in _walk(out["doc"]))
    assert "bad link" in texts and "obfuscated" in texts


async def test_html_without_h1_falls_back_to_title_tag() -> None:
    html = "<html><head><title>From Title Tag</title></head><body><p>Body text here.</p></body></html>"
    out = await _upload(html.encode("utf-8"), "doc.html")
    assert out["article"].title == "From Title Tag"
    assert out["doc"]["content"] == [
        {"type": "paragraph", "content": [{"type": "text", "text": "Body text here."}]}
    ]


async def test_html_fragment_without_body_is_accepted() -> None:
    out = await _upload(b"<h2>Fragment</h2>Loose text<br>next line", "frag.html")
    assert out["article"].title == "frag"
    assert out["doc"]["content"][1] == {
        "type": "paragraph",
        "content": [
            {"type": "text", "text": "Loose text"},
            {"type": "hardBreak"},
            {"type": "text", "text": "next line"},
        ],
    }


async def test_html_non_utf8_is_rejected() -> None:
    async with AsyncSessionLocal() as db:
        with pytest.raises(InvalidFile):
            await upload_service.process_upload(
                db,
                content="<p>café</p>".encode("latin-1"),
                ext=".html",
                original_filename="bad.html",
                extraction_service=LocalExtractionService(),
            )


async def test_markdown_mermaid_block_keeps_language() -> None:
    md = "# Diagrams\n\n```mermaid\ngraph TD\n  A-->B\n```\n"
    out = await _upload(md.encode("utf-8"), "diagram.md")
    blocks = [n for n in _walk(out["doc"]) if n["type"] == "codeBlock"]
    assert blocks[0]["attrs"]["language"] == "mermaid"
    assert "A-->B" in blocks[0]["content"][0]["text"]


async def test_upload_endpoint_accepts_html_and_rejects_other_extensions(client: AsyncClient) -> None:
    ok = await client.post(
        "/api/admin/upload",
        headers=ADMIN_HDR,
        files={"file": ("post.html", b"<h1>Hello</h1><p>World</p>", "text/html")},
    )
    assert ok.status_code == 200, ok.text
    assert "draft_id" in ok.json()

    bad = await client.post(
        "/api/admin/upload",
        headers=ADMIN_HDR,
        files={"file": ("post.exe", b"MZ", "application/octet-stream")},
    )
    assert bad.status_code == 400
    assert bad.json()["detail"]["code"] == "invalid_extension"


# ── Mermaid in HTML: <div class="mermaid">, <br/> labels, rendered SVGs ───────

def _blocks(html: str) -> list[dict]:
    return json.loads(upload_service._html_to_tiptap(html))["content"]


def _svg_xml(node: dict) -> str:
    from urllib.parse import unquote
    import xml.etree.ElementTree as ET

    prefix = "data:image/svg+xml;charset=utf-8,"
    assert node["type"] == "image"
    assert node["attrs"]["src"].startswith(prefix)
    xml = unquote(node["attrs"]["src"][len(prefix):])
    ET.fromstring(xml)  # must be well-formed XML to render as an image
    return xml


async def test_div_mermaid_becomes_dedented_mermaid_code_block() -> None:
    blocks = _blocks('<div class="mermaid">\n      graph TD\n        A-->B\n    </div>')
    assert blocks == [{
        "type": "codeBlock",
        "attrs": {"language": "mermaid"},
        "content": [{"type": "text", "text": "graph TD\n  A-->B"}],
    }]


@pytest.mark.parametrize("html", [
    '<div class="mermaid">graph TD\n  A[Line1<br>Line2]-->B</div>',
    '<pre class="mermaid">graph TD\n  A[Line1<br/>Line2]-->B</pre>',
    '<pre><code class="language-mermaid">graph TD\n  A[Line1<br>Line2]-->B</code></pre>',
])
async def test_br_inside_mermaid_label_is_preserved(html: str) -> None:
    (block,) = _blocks(html)
    assert block["content"][0]["text"] == "graph TD\n  A[Line1<br/>Line2]-->B"


_RENDERED_SVG = (
    '<div class="mermaid" data-processed="true">'
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
    'id="mermaid-1" width="100%" viewbox="0 0 120 40" onload="alert(1)">'
    '<script>alert(2)</script>'
    '<a href="javascript:alert(3)"><text>link</text></a>'
    '<use href="#arrow"/>'
    '<foreignObject width="50" height="20"><div><p>Line1<br>Line2&nbsp;x</p></div></foreignObject>'
    '</svg></div>'
)


async def test_rendered_mermaid_svg_becomes_sanitized_svg_image() -> None:
    (node,) = _blocks(_RENDERED_SVG)
    xml = _svg_xml(node)
    assert node["attrs"]["alt"] == "Diagram"
    assert 'viewBox="0 0 120 40"' in xml  # SVG casing restored
    assert "<foreignObject" in xml
    assert 'width="120"' in xml and 'height="40"' in xml  # intrinsic size from viewBox
    assert "Line1" in xml and "Line2" in xml
    for forbidden in ("<script", "alert", "onload", "javascript"):
        assert forbidden not in xml
    assert 'href="#arrow"' in xml  # internal references survive
    # Declaring the reserved xmlns namespace makes browsers reject the image.
    assert "http://www.w3.org/2000/xmlns/" not in xml
    assert xml.startswith('<svg xmlns="http://www.w3.org/2000/svg"')


async def test_standalone_diagram_svg_kept_and_icon_svg_dropped() -> None:
    blocks = _blocks(
        '<svg aria-roledescription="flowchart-v2" viewBox="0 0 10 10"><rect/></svg>'
        '<p>Text<svg viewBox="0 0 1 1"><path d="M0 0"/></svg> more</p>'
        '<svg class="icon"><path/></svg>'
    )
    assert [b["type"] for b in blocks] == ["image", "paragraph"]
    _svg_xml(blocks[0])
    # An inline icon is dropped without splitting its paragraph.
    texts = [n["text"] for n in blocks[1]["content"]]
    assert "".join(texts) == "Text more"


async def test_oversized_svg_is_skipped() -> None:
    huge = '<svg id="mermaid-x">' + "<rect/>" * 400_000 + "</svg>"
    assert _blocks(f"<p>before</p>{huge}<p>after</p>") == [
        {"type": "paragraph", "content": [{"type": "text", "text": "before"}]},
        {"type": "paragraph", "content": [{"type": "text", "text": "after"}]},
    ]


# ── Diagram source stays out of the auto-generated summary and tags ───────────

_DIAGRAM_WORDS = ("graph", "-->", "sequencediagram", "flowchart", "upload", "parse")


@pytest.mark.parametrize("filename, content", [
    ("diagrams.md",
     "# Diagrams\n\nProse about caching layers.\n\n"
     "```mermaid\ngraph LR\n  Upload --> Parse\n```\n\n"
     "~~~mermaid\nsequenceDiagram\n  Upload->>Parse: go\n~~~\n\n"
     "More prose about caching.\n"),
    ("diagrams.html",
     '<h1>Diagrams</h1><p>Prose about caching layers.</p>'
     '<div class="mermaid">graph LR\n  Upload --> Parse</div>'
     '<pre><code class="language-mermaid">flowchart TD\n  Upload --> Parse</code></pre>'
     '<svg id="mermaid-9" viewBox="0 0 1 1"><text>Upload Parse</text></svg>'
     '<p>More prose about caching.</p>'),
])
async def test_diagram_source_excluded_from_seo_summary_and_tags(filename: str, content: str) -> None:
    out = await _upload(content.encode("utf-8"), filename)
    summary = out["article"].summary.lower()
    tags = json.loads(out["article"].tags)

    assert summary.startswith("prose about caching layers.")
    assert "caching" in tags
    for word in _DIAGRAM_WORDS:
        assert word not in summary, f"{word!r} leaked into summary: {summary!r}"
        assert word not in tags, f"{word!r} leaked into tags: {tags!r}"
    # The diagrams themselves are still in the body.
    langs = [n["attrs"]["language"] for n in _walk(out["doc"]) if n["type"] == "codeBlock"]
    assert langs.count("mermaid") == 2


# ── Documents the editor would reject (TipTap discards the whole doc) ─────────

def _assert_editor_valid(node: dict) -> None:
    """The invariants that made real uploads open as an empty editor."""
    for n in _walk(node):
        if n.get("type") == "text":
            assert n["text"], "empty text node"
            types = [m["type"] for m in n.get("marks", [])]
            assert "code" not in types or types == ["code"], f"code combined with {types}"


async def test_markdown_code_inside_link_or_bold_keeps_only_code_mark() -> None:
    doc = json.loads(upload_service._markdown_to_tiptap(
        "See [`docs/page.html`](https://example.com/p) and **`make verify`** now.\n"
    ))
    _assert_editor_valid(doc)
    code = [n for n in _walk(doc) if n.get("type") == "text" and n["text"] == "docs/page.html"]
    assert code and code[0]["marks"] == [{"type": "code"}]


async def test_markdown_blank_table_cell_has_no_empty_text_node() -> None:
    doc = json.loads(upload_service._markdown_to_tiptap(
        "|  | A |\n|---|---|\n| **row** | 1 |\n| | |\n"
    ))
    _assert_editor_valid(doc)
    assert [n["type"] for n in doc["content"]] == ["table"]


# ── Hand-made / generated charts (not Mermaid) in HTML ────────────────────────

_CHART_PAGE = """<!DOCTYPE html><html><head>
<style>@import url(https://fonts.example/x.css);
:root{--pos:light-dark(#257de0,#338ced)} .pos{fill:var(--pos)} svg{width:100%}</style>
</head><body>
<p>Before.</p>
<figure><div class="scroll"><svg viewBox="0 0 760 266" role="img" aria-labelledby="t">
<title id="t">Effect of AI tools</title><rect class="pos" x="0" y="0" width="100" height="18"/>
</svg></div></figure>
<p>Icon <svg role="img" aria-label="GitHub" viewBox="0 0 24 24"><path d="M0 0"/></svg> link.</p>
<svg viewBox="0 0 800 400" aria-hidden="true"><title>Decoration</title><rect/></svg>
<p>After.</p>
</body></html>"""


async def test_labelled_chart_svg_kept_with_page_css_and_title_alt() -> None:
    blocks = _blocks(_CHART_PAGE)
    assert [b["type"] for b in blocks] == ["paragraph", "image", "paragraph", "paragraph"]
    chart = blocks[1]
    assert chart["attrs"]["alt"] == "Effect of AI tools"
    xml = _svg_xml(chart)
    # The page's classes and variables travel with the chart; @import does not.
    assert ".pos{fill:var(--pos)}" in xml and "--pos:light-dark" in xml
    assert "@import" not in xml and "fonts.example" not in xml
    # Light colours to match the light panel; page CSS cannot resize the canvas.
    assert "color-scheme:light;width:760px;height:266px" in xml
    # Small labelled icon and aria-hidden decoration are still dropped.
    assert "".join(n["text"] for n in blocks[2]["content"]) == "Icon  link."
    assert "Decoration" not in json.dumps(blocks)


# ── Markdown link schemes (same allow-list as HTML) ───────────────────────────

@pytest.mark.parametrize("url", [
    "javascript:alert(1)", "JaVaScRiPt:alert(1)", "javascript&#58;alert(1)",
    "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==", "vbscript:msgbox(1)",
])
async def test_markdown_unsafe_link_keeps_text_drops_link(url: str) -> None:
    doc = json.loads(upload_service._markdown_to_tiptap(f"Click [here](<{url}>) now.\n"))
    texts = [n for n in _walk(doc) if n.get("type") == "text"]
    assert "".join(n["text"] for n in texts) == "Click here now."
    assert not any(m["type"] == "link" for n in texts for m in n.get("marks", []))


@pytest.mark.parametrize("url", ["https://example.com/a", "mailto:a@example.com", "/relative", "#section"])
async def test_markdown_safe_link_kept(url: str) -> None:
    doc = json.loads(upload_service._markdown_to_tiptap(f"[here]({url})\n"))
    marks = [m for n in _walk(doc) if n.get("type") == "text" for m in n.get("marks", [])]
    assert marks == [{"type": "link", "attrs": {"href": url}}]

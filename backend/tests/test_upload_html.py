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

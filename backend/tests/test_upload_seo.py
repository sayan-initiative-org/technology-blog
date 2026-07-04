from __future__ import annotations

import json

import pytest

from app.core.database import AsyncSessionLocal
from app.core.extraction import LocalExtractionService
from app.dao import article_dao
from app.services import upload_service

pytestmark = pytest.mark.asyncio


_ARTICLE_MD = """# How Distributed Consensus Actually Works

Distributed consensus lets a cluster of unreliable machines agree on a single
value even when some of them crash or the network partitions. Raft and Paxos
are the two protocols engineers reach for most often when building a
replicated log, and understanding their tradeoffs matters before you pick a
consensus library. Consensus, replication, and fault tolerance work together
to keep distributed databases consistent.

## Why Raft Won Over Paxos

Raft was designed for understandability. Paxos, while foundational, is
notoriously hard to implement correctly in production database systems.
"""

_THIN_MD = "# X\n"


async def test_markdown_upload_populates_seo_summary_and_tags() -> None:
    async with AsyncSessionLocal() as db:
        result = await upload_service.process_upload(
            db,
            content=_ARTICLE_MD.encode("utf-8"),
            ext=".md",
            original_filename="consensus.md",
            extraction_service=LocalExtractionService(),
        )
        article = await article_dao.get_by_id(db, result["draft_id"])
        assert article is not None

        assert article.summary is not None
        assert len(article.summary) <= 156  # target + ellipsis
        assert "Distributed consensus" in article.summary

        tags = json.loads(article.tags)
        assert 1 <= len(tags) <= 5
        assert all(tag == tag.lower() for tag in tags)
        assert len(tags) == len(set(tags))


async def test_thin_document_does_not_crash_and_yields_sane_defaults() -> None:
    async with AsyncSessionLocal() as db:
        result = await upload_service.process_upload(
            db,
            content=_THIN_MD.encode("utf-8"),
            ext=".md",
            original_filename="thin.md",
            extraction_service=LocalExtractionService(),
        )
        article = await article_dao.get_by_id(db, result["draft_id"])
        assert article is not None

        # Title-only, single-char document: nothing substantive to summarize or tag.
        assert article.summary is None
        assert json.loads(article.tags) == []

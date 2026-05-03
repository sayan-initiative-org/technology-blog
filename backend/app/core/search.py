from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.core.config import settings


@dataclass
class ArticleIndexDoc:
    id: str
    title: str
    summary: str | None
    slug: str
    published_at: str | None  # ISO string


class MeilisearchClient:
    INDEX_NAME = "articles"

    def __init__(self, url: str, api_key: str | None = None) -> None:
        self._client = httpx.AsyncClient(base_url=url, timeout=10.0)
        self._headers: dict[str, str] = (
            {"Authorization": f"Bearer {api_key}"} if api_key else {}
        )

    async def index_article(self, article: ArticleIndexDoc) -> None:
        """Add or replace an article document in the Meilisearch index."""
        payload = {
            "id": article.id,
            "title": article.title,
            "summary": article.summary or "",
            "slug": article.slug,
            "published_at": article.published_at,
        }
        response = await self._client.put(
            f"/indexes/{self.INDEX_NAME}/documents",
            json=[payload],
            headers=self._headers,
        )
        response.raise_for_status()

    async def delete_article(self, article_id: str) -> None:
        """Remove an article document from the Meilisearch index."""
        response = await self._client.delete(
            f"/indexes/{self.INDEX_NAME}/documents/{article_id}",
            headers=self._headers,
        )
        # 404 is acceptable — document may not have been indexed yet
        if response.status_code not in (200, 202, 204, 404):
            response.raise_for_status()

    async def search(self, query: str) -> list[dict]:  # type: ignore[type-arg]
        """Search articles with highlights on title and summary fields."""
        response = await self._client.post(
            f"/indexes/{self.INDEX_NAME}/search",
            json={
                "q": query,
                "attributesToHighlight": ["title", "summary"],
                "limit": 20,
            },
            headers=self._headers,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("hits", [])

    async def ensure_index(self) -> None:
        """Create the articles index if it does not exist, then set searchable attributes."""
        # Create index (idempotent)
        create_resp = await self._client.post(
            "/indexes",
            json={"uid": self.INDEX_NAME, "primaryKey": "id"},
            headers=self._headers,
        )
        # 201 = created, 200 = already exists — both acceptable
        if create_resp.status_code not in (200, 201, 202):
            # Index already exists returns 409 from some Meilisearch versions
            if create_resp.status_code != 409:
                create_resp.raise_for_status()

        # Set searchable attributes
        settings_resp = await self._client.patch(
            f"/indexes/{self.INDEX_NAME}/settings",
            json={"searchableAttributes": ["title", "summary"]},
            headers=self._headers,
        )
        if settings_resp.status_code not in (200, 202):
            settings_resp.raise_for_status()


def get_meilisearch_client() -> MeilisearchClient:
    return MeilisearchClient(
        url=settings.meilisearch_url,
        api_key=settings.meilisearch_api_key,
    )


# Module-level singleton used by routers
meilisearch_client = get_meilisearch_client()

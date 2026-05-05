from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def fts_search(db: AsyncSession, query: str) -> list[dict]:  # type: ignore[type-arg]
    """Search published articles using PostgreSQL full-text search."""
    sql = text("""
        SELECT
            a.id,
            a.title,
            a.summary,
            a.slug,
            a.published_at,
            q.theme_title AS quarter_theme,
            ts_headline('english', a.title, plainto_tsquery('english', :q),
                        'MaxWords=10, MinWords=5') AS title_headline,
            ts_headline('english', COALESCE(a.summary, ''), plainto_tsquery('english', :q),
                        'MaxWords=20, MinWords=10') AS summary_headline
        FROM articles a
        LEFT JOIN quarters q ON q.id = a.quarter_id
        WHERE a.deleted_at IS NULL
          AND a.status = 'published'
          AND to_tsvector('english', a.title || ' ' || COALESCE(a.summary, ''))
              @@ plainto_tsquery('english', :q)
        ORDER BY
            ts_rank(
                to_tsvector('english', a.title || ' ' || COALESCE(a.summary, '')),
                plainto_tsquery('english', :q)
            ) DESC
        LIMIT 20
    """)
    result = await db.execute(sql, {"q": query})
    rows = result.mappings().all()
    return [dict(r) for r in rows]

# Most Popular Homepage — Architecture Decisions
**Date:** 2026-05-24
**Mode:** Full Feasibility
**Verdict:** GO

---

## Context

Three open architecture questions surfaced during BA spec for the `most-popular-homepage` epic. All three resolved below.

Stack: FastAPI + SQLAlchemy 2.0 (Mapped[T] style) + PostgreSQL + asyncpg (production), aiosqlite (test). Single-host deployment.

---

## Decision 1: Composite index on `reactions(article_id, created_at)`

**Verdict: Add it.**

### Problem
The windowed Most Popular query aggregates reactions within a rolling date window:
```sql
SELECT article_id, COUNT(*) AS windowed_count
FROM reactions
WHERE created_at >= now() - interval '{window_days} days'
GROUP BY article_id
ORDER BY windowed_count DESC
```
Existing index: only `ix_reactions_session_token`. Without a covering index on `(article_id, created_at)`, Postgres performs a full table scan on every homepage load.

### Resolution
Add composite index `ix_reactions_article_id_created_at` on `(article_id, created_at)` via a new Alembic migration (0007).

### Migration shape
```python
op.create_index(
    "ix_reactions_article_id_created_at",
    "reactions",
    ["article_id", "created_at"]
)
```

### What would change this
- If reactions table stays small (< 10k rows forever), index is harmless but unnecessary. Keep it anyway — it costs nothing and protects against growth.

---

## Decision 2: Site config read pattern

**Verdict: Per-request DB read. No cache.**

### Options considered

| Option | Shape | Risk |
|--------|-------|------|
| Per-request DB read | Single-row SELECT on every homepage load | Negligible — single-row PK lookup on PostgreSQL is < 1ms |
| In-process LRU / TTL cache | Cache config for N seconds, invalidate on PATCH | Stale-config window: PATCH succeeds but homepage uses old value for up to TTL seconds |
| Redis cache | Shared cache across processes | Over-engineered for single-host; adds operational dependency |

### Resolution
Per-request DB read. Single typed row, PK lookup — < 1ms on PostgreSQL. No cache means PATCH is immediately reflected on next homepage load. Matches the project's single-host constraint and the existing pattern (no caching layer exists anywhere in the codebase).

### What would change this
- Multiple backend processes (e.g. Gunicorn with 4 workers) where a shared cache would prevent inter-process stale reads. At that point, a short TTL in-process cache (30s) is the right next step — not Redis.

---

## Decision 3: `site_config` table design

**Verdict: Single typed row per config domain.**

### Options considered

| Option | Shape | Tradeoff |
|--------|-------|----------|
| **Typed row** | One row with typed columns per config domain (`homepage_threshold INT`, `homepage_window_days INT`, `homepage_max_articles INT`) | Clean Pydantic mapping, validates at write, fits `Mapped[T]` pattern |
| Key-value pairs | One row per key (`key TEXT, value TEXT`) | Flexible for arbitrary keys but requires type coercion at read time, no DB-level validation |
| JSON blob column | One row, one `config JSONB` column | Schema-less — no DB constraint, harder to query, harder to validate |

### Resolution
Single typed row per config domain. One `site_config` table, one row for homepage settings (upserted on PATCH, inserted with defaults on first boot if missing).

### Model shape (follows existing `Mapped[T]` convention)
```python
class SiteConfig(Base):
    __tablename__ = "site_config"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    domain: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # e.g. "homepage"
    homepage_threshold: Mapped[int] = mapped_column(Integer, default=5)
    homepage_window_days: Mapped[int] = mapped_column(Integer, default=60)
    homepage_max_articles: Mapped[int] = mapped_column(Integer, default=6)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
```

### Default handling
DAO `get_homepage_config()` does a `SELECT WHERE domain='homepage'`. If no row exists, returns hardcoded defaults (`threshold=5, window_days=60, max_articles=6`) without inserting — keeps first-boot clean.

### What would change this
- If config domains multiply (e.g. archive settings, newsletter settings), add columns to the same table under new domain rows — don't switch to key-value.

---

## Implementation order

1. **Migration 0007** — add `ix_reactions_article_id_created_at` index + create `site_config` table
2. **US-002** — SiteConfig model, DAO, service, admin endpoints (GET/PATCH `/admin/site-config/homepage`)
3. **US-001** — update `get_home_sections()` to read config + run windowed query
4. **US-003** — frontend: conditional render of Most Popular section

---

## Next step
Hand to `/backend-code-generator` starting with US-002 (site_config store), then US-001 (windowed query), then `/frontend-code-generator` for US-003.

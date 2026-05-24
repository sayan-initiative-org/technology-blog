---
id: US-001
epic: EPIC-most-popular-homepage
title: Most Popular backend query with threshold + window
status: draft
priority: P1
estimate: M
created: 2026-05-24
updated: 2026-05-24
depends_on: [US-002-site-config-store]
tags: [backend, home, reactions, query, site-config]
---

# Most Popular Backend Query with Threshold + Window

## Story

**As a** homepage visitor
**I want** the Most Popular section to show only genuinely popular articles
**So that** I trust the list reflects real community engagement

## Context

**Epic:** most-popular-homepage
**Journey point:** Homepage load — the visitor sees the Most Popular section populated with articles that have attracted meaningful reactions within a recent time window, rather than all-time stale reaction counts.
**Why now:** The current `GET /home` implementation populates `most_popular` via `get_published_ordered_by_reactions`, which sorts on `Article.reaction_count` — a denormalized column that never resets. This produces a frozen list that does not reflect current engagement. Replacing it with a windowed query against the live `reactions` table restores trust in the section and aligns with the "genuine popularity" product intent.

**Relevant code locations (do not modify in this story — reference only):**
- Router: `backend/app/api/v1/home.py` — `GET /home` → `article_service.get_home_sections`
- Service: `backend/app/services/article_service.py` — `get_home_sections` calls `article_dao.get_published_ordered_by_reactions`
- DAO (to be replaced): `backend/app/dao/article_dao.py:52` — `get_published_ordered_by_reactions(db, limit)` orders by `Article.reaction_count DESC`
- Schema (unchanged): `backend/app/schemas/article.py` — `HomePageResponse.most_popular: list[ArticleCardSchema]`
- ORM models:
  - `backend/app/models/article.py` — columns: `id`, `status`, `published_at`, `deleted_at`, `reaction_count`
  - `backend/app/models/reaction.py` — columns: `id`, `article_id`, `emoji`, `created_at`

## Acceptance Criteria (Given-When-Then)

### Scenario 1 — Happy path: articles exceed threshold

- **Given** the `site_config` table contains a row with `threshold=5`, `window_days=30`, `max_articles=6`
- **And** articles A, B, C, and D are published (`status="published"`, `deleted_at IS NULL`)
- **And** within the last 30 days, article A has 10 reactions, B has 7, C has 5, D has 3
- **When** `GET /home` is called
- **Then** `most_popular` contains exactly articles A and B (windowed count > 5)
- **And** they are ordered A first, B second (descending by windowed count)
- **And** the response is HTTP 200

### Scenario 2 — Threshold not met: no article qualifies

- **Given** the `site_config` table contains `threshold=5`, `window_days=30`, `max_articles=6`
- **And** all published articles have 5 or fewer reactions within the last 30 days
- **When** `GET /home` is called
- **Then** `most_popular` is an empty array `[]`
- **And** no error is raised — HTTP 200 is returned with the other sections (`latest`, `curated_picks`) populated normally

### Scenario 3 — Edge: more qualifiers than max_articles

- **Given** the `site_config` table contains `threshold=5`, `window_days=30`, `max_articles=6`
- **And** exactly 7 published articles each have more than 5 reactions within the last 30 days
- **When** `GET /home` is called
- **Then** `most_popular` contains exactly 6 articles (the top 6 by windowed reaction count)
- **And** the 7th article (lowest windowed count among the 7) is absent

### Scenario 4 — Tiebreak: equal windowed counts

- **Given** two published articles X and Y each have exactly 8 windowed reactions
- **And** article X was published more recently than Y (`published_at` of X > `published_at` of Y)
- **When** `GET /home` is called
- **Then** article X appears before article Y in `most_popular`

### Scenario 5 — Reactions outside the window are excluded

- **Given** article E has 20 reactions, but all of them were created more than `window_days` days ago
- **And** article F has 6 reactions all within the window
- **And** `threshold=5`
- **When** `GET /home` is called
- **Then** article E does not appear in `most_popular`
- **And** article F appears in `most_popular`

### Scenario 6 — Unpublished and soft-deleted articles are excluded

- **Given** article G has `status="draft"` and 50 windowed reactions
- **And** article H has `status="published"` but `deleted_at IS NOT NULL` and 50 windowed reactions
- **When** `GET /home` is called
- **Then** neither G nor H appears in `most_popular`

### Scenario 7 — site_config row missing: defaults apply

- **Given** the `site_config` table has no row (or the expected config key is absent)
- **And** 3 published articles each have more than 5 reactions within the last 60 days
- **When** `GET /home` is called
- **Then** the query falls back to default values: `threshold=5`, `window_days=60`, `max_articles=6`
- **And** `most_popular` is populated using those defaults
- **And** the response is HTTP 200 — no error is raised due to missing config

## Behavioral Contract

**Endpoint:** `GET /home` (unchanged — this story modifies the query behind it, not the route signature)

**Inputs:** None (the endpoint takes no parameters; config is read from `site_config`)

**Config values consumed (read from `site_config`, defaults apply if row absent):**

| Key | Type | Default | Meaning |
|-----|------|---------|---------|
| `threshold` | integer | 5 | Minimum windowed reaction count an article must exceed to qualify |
| `window_days` | integer | 60 | Number of trailing days to count reactions from |
| `max_articles` | integer | 6 | Maximum articles returned in `most_popular` |

**Output:** `HomePageResponse.most_popular: list[ArticleCardSchema]`
- Length: 0 to `max_articles` (inclusive)
- Sorted: descending by windowed reaction count; tiebreak by `published_at DESC`
- Empty array signals "section hidden" to the frontend — no separate flag is needed

**Windowed count definition:**

```
COUNT(reactions.id)
WHERE reactions.article_id = article.id
  AND reactions.created_at >= now() - INTERVAL '<window_days> days'
```

**Eligibility filter for articles:**

```
articles.status = 'published'
AND articles.deleted_at IS NULL
AND windowed_count > threshold
```

**Side effects:** None. This is a read-only query. No writes to any table.

**Schema changes:** None. `HomePageResponse`, `ArticleCardSchema`, and all existing schemas are unchanged.

## Non-Functional Requirements

- **Performance:** The windowed GROUP BY query must resolve in < 500ms at p95. This places an implicit indexing requirement on `reactions.created_at` and/or `reactions.article_id` — see Open Questions.
- **Correctness:** Windowed count uses live data from the `reactions` table, not the denormalized `Article.reaction_count` column. The `reaction_count` column is not touched by this story.
- **Tiebreaker:** When two articles share the same windowed reaction count, the one with the later `published_at` date ranks first.
- **Fallback:** If `site_config` is unavailable (missing row, table not yet populated), the service must not error. It must silently substitute the default values (`threshold=5`, `window_days=60`, `max_articles=6`) and complete the response normally.
- **Isolation:** The change must not affect `latest` or `curated_picks` sections returned by `GET /home`.
- **Async:** All DB access must use `AsyncSession` (SQLAlchemy async). No blocking I/O.
- **Error handling:** If the database is unavailable, `GET /home` returns HTTP 503 via the existing FastAPI exception handler — no partial response. This is existing behavior; no change required for this story.
- **No logging of reaction data:** Individual user reactions must not appear in application logs.

## Dependencies

**Stories:**
- **US-002 (site_config store)** — must be deployed before this query can read `threshold`, `window_days`, and `max_articles` from the database. Until US-002 lands, the fallback defaults apply in production. Development and testing of US-001 can use defaults throughout.

**Backend prereqs:**
- `reactions` table must exist with columns `id`, `article_id`, `emoji`, `created_at` — already present per `backend/app/models/reaction.py`.
- `articles` table must expose `status`, `published_at`, `deleted_at` — already present per `backend/app/models/article.py`.
- The existing `HomePageResponse.most_popular` field is reused without schema modification.
- The existing `article_dao.get_published_ordered_by_reactions` function is replaced by a new DAO function. The old function may remain if other callers exist; if it has no other callers, it is eligible for removal (verify before deleting).

**Data / config:**
- No new environment variables required.
- No new pydantic-settings keys required.

**Frontend prereqs:** None. The response shape is unchanged.

## Out of Scope

- Reaction type weighting — all `emoji` values count equally toward the windowed total
- Personalised popularity (per-user or per-session ranking)
- Author notifications triggered by popularity threshold crossing
- Changes to how `Article.reaction_count` is maintained or used elsewhere
- Any UI change — the frontend consumes the existing `most_popular` array field

## Open Questions for Architect

1. **Index strategy:** The windowed GROUP BY joins `articles` to `reactions` on `article_id` and filters `reactions.created_at >= now() - interval`. Does `reactions` need a composite index on `(article_id, created_at)` to keep the query below the 500ms p95 SLA at scale (e.g. tens of thousands of reactions)? A single-column index on `created_at` alone would support the window filter but not the per-article grouping efficiently. Decision needed before the migration for this story is written.

2. **site_config read pattern:** Should the service fetch config values with a single `SELECT` at request time (simple, always fresh) or rely on an in-process cache with a short TTL (e.g. 60 seconds) to reduce DB load on a high-traffic homepage? The tradeoff is consistency vs. DB query overhead per `GET /home` call. If the cache approach is preferred, what invalidation mechanism is expected?

3. **DAO function naming and placement:** The new windowed query is more complex than the existing `get_published_ordered_by_reactions`. Should it live in `article_dao.py` (alongside other article queries) or in a new `reaction_dao.py` (since it aggregates from the `reactions` table)? The grouping is on reactions but the result set is articles — either location is defensible. Architect should decide to prevent divergent conventions.

## Definition of Done

- [ ] A new DAO function replaces `get_published_ordered_by_reactions` as the data source for `most_popular` in `article_service.get_home_sections`
- [ ] The new query filters to `status="published"`, `deleted_at IS NULL`, windowed count > threshold, ordered by windowed count DESC then `published_at DESC`, limited to `max_articles`
- [ ] Config values (`threshold`, `window_days`, `max_articles`) are read from `site_config`; hard-coded defaults (`5`, `60`, `6`) apply when the row is absent
- [ ] All 7 acceptance scenarios pass via automated tests
- [ ] `latest` and `curated_picks` sections are unaffected (regression tested)
- [ ] Index decision from Open Question 1 is resolved; migration written if index is required
- [ ] p95 query time < 500ms verified on a representative dataset in staging
- [ ] OpenAPI schema for `GET /home` remains unchanged (response shape is the same)
- [ ] `/pr-review-backend` passes

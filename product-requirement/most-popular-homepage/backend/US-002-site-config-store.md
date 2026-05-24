---
id: US-002
epic: EPIC-most-popular-homepage
title: Site config store for homepage settings
status: draft
priority: P0
estimate: M
created: 2026-05-24
updated: 2026-05-24
depends_on: []
tags: [backend, admin, site-config, persistence, homepage]
---

# Site Config Store for Homepage Settings

## Story

**As an** Admin or Super Admin
**I want** to configure the Most Popular section's threshold, time window, and max articles via an API
**So that** I can tune the section to match the blog's current traffic and content cadence without touching environment variables or redeploying the service

## Context

**Epic:** most-popular-homepage
**Journey point:** Admin tooling — an admin or super admin navigates to site configuration and adjusts the three homepage parameters that control which articles qualify as "most popular."
**Why now:** US-001 (the windowed Most Popular query) reads `threshold`, `window_days`, and `max_articles` from a `site_config` table at request time. That table does not exist yet. US-002 creates the table, the model, the DAO, the service layer, and the two admin API endpoints that read and write those values. US-001 cannot go to production until US-002 is deployed.

**Relevant code locations (do not modify in this story — reference only):**
- Auth middleware / current-user dependency: `backend/app/api/deps.py` (or equivalent — verify path before implementing)
- Role literals on the ORM model: `backend/app/models/user.py` — `role` column; observed values: `"user"`, `"contributor"`, `"admin"`, `"super_admin"`
- Existing admin routers: `backend/app/api/v1/admin_articles.py`, `admin_users.py`, etc. — follow naming and auth injection patterns established there
- Config baseline: `backend/app/core/config.py` — environment-driven settings; `site_config` values are NOT added here (they require DB persistence)

**Assumptions baked into this story:**
1. A `site_config` table is introduced with a single typed row per config domain (domain key `"homepage"`). The alternative key-value approach is listed as an open question for the architect.
2. The table is managed via an Alembic migration — no auto-create at runtime.
3. There is at most one row per domain. If the row is absent, defaults are returned in-process — no row is auto-inserted on GET.
4. PATCH is partial: fields absent from the request body are left unchanged in the DB.

## Acceptance Criteria (Given-When-Then)

### Scenario 1 — Happy path: read existing config

- **Given** the `site_config` table has a row with `domain="homepage"`, `threshold=10`, `window_days=30`, `max_articles=4`
- **And** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `GET /admin/site-config/homepage` is called
- **Then** the response is HTTP 200
- **And** the response body is `{"threshold": 10, "window_days": 30, "max_articles": 4}`

### Scenario 2 — Happy path: update config

- **Given** the `site_config` table has a row with `domain="homepage"`, `threshold=5`, `window_days=60`, `max_articles=6`
- **And** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `PATCH /admin/site-config/homepage` is called with body `{"threshold": 3, "window_days": 14}`
- **Then** the response is HTTP 200
- **And** the response body is `{"threshold": 3, "window_days": 14, "max_articles": 6}` (unchanged field preserved)
- **And** the row in `site_config` is updated to reflect the new values
- **And** the next call to `GET /home` uses `threshold=3` and `window_days=14`

### Scenario 3 — Happy path: PATCH creates row when none exists

- **Given** the `site_config` table has no row for `domain="homepage"`
- **And** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `PATCH /admin/site-config/homepage` is called with body `{"threshold": 8}`
- **Then** a new row is inserted with `threshold=8`, `window_days=60` (default), `max_articles=6` (default)
- **And** the response is HTTP 200 with body `{"threshold": 8, "window_days": 60, "max_articles": 6}`

### Scenario 4 — Validation error: threshold below minimum

- **Given** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `PATCH /admin/site-config/homepage` is called with body `{"threshold": 0}`
- **Then** the response is HTTP 422 Unprocessable Entity
- **And** the response detail identifies the field `threshold` as invalid
- **And** the `site_config` row is not modified

### Scenario 5 — Validation error: window_days below minimum

- **Given** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `PATCH /admin/site-config/homepage` is called with body `{"window_days": 0}`
- **Then** the response is HTTP 422 Unprocessable Entity
- **And** the response detail identifies the field `window_days` as invalid
- **And** the `site_config` row is not modified

### Scenario 6 — Validation error: max_articles out of range

- **Given** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `PATCH /admin/site-config/homepage` is called with body `{"max_articles": 7}`
- **Then** the response is HTTP 422 Unprocessable Entity
- **And** the response detail identifies the field `max_articles` as invalid
- **And** the `site_config` row is not modified

### Scenario 7 — Auth error: insufficient role on GET

- **Given** the caller is authenticated with role `"user"` or `"contributor"`
- **When** `GET /admin/site-config/homepage` is called
- **Then** the response is HTTP 403 Forbidden
- **And** the response detail does not expose any config values

### Scenario 8 — Auth error: insufficient role on PATCH

- **Given** the caller is authenticated with role `"user"` or `"contributor"`
- **When** `PATCH /admin/site-config/homepage` is called with any body
- **Then** the response is HTTP 403 Forbidden
- **And** the `site_config` row is not modified

### Scenario 9 — Auth error: unauthenticated request

- **Given** no `Authorization` header is present (or the JWT is expired/invalid)
- **When** either `GET` or `PATCH` on `/admin/site-config/homepage` is called
- **Then** the response is HTTP 401 Unauthorized

### Scenario 10 — Edge: first boot, no config row, GET returns defaults

- **Given** the `site_config` table has no row for `domain="homepage"` (first boot or never configured)
- **And** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `GET /admin/site-config/homepage` is called
- **Then** the response is HTTP 200
- **And** the response body is `{"threshold": 5, "window_days": 60, "max_articles": 6}` (system defaults)
- **And** no row is written to `site_config` — the defaults are returned in-process only

### Scenario 11 — Edge: PATCH with empty body

- **Given** the `site_config` table has a row with `threshold=5`, `window_days=60`, `max_articles=6`
- **And** the caller is authenticated with role `"admin"` or `"super_admin"`
- **When** `PATCH /admin/site-config/homepage` is called with body `{}`
- **Then** the response is HTTP 200
- **And** the response body is `{"threshold": 5, "window_days": 60, "max_articles": 6}` (all values unchanged)

## Behavioral Contract

### Endpoints

#### GET /admin/site-config/homepage

Reads the current homepage configuration. Returns defaults if no DB row exists.

| Attribute | Value |
|-----------|-------|
| Method | GET |
| Path | `/admin/site-config/homepage` |
| Auth | JWT required; role must be `"admin"` or `"super_admin"` |
| Request body | None |
| Success response | HTTP 200, `HomepageConfigSchema` |
| Auth failure | HTTP 403 (wrong role) or HTTP 401 (no/invalid token) |
| Side effects | None — read-only |

#### PATCH /admin/site-config/homepage

Partially or fully updates the homepage configuration. If no DB row exists, a new row is inserted using provided values merged with defaults for omitted fields.

| Attribute | Value |
|-----------|-------|
| Method | PATCH |
| Path | `/admin/site-config/homepage` |
| Auth | JWT required; role must be `"admin"` or `"super_admin"` |
| Request body | `HomepageConfigPatchSchema` (all fields optional) |
| Success response | HTTP 200, `HomepageConfigSchema` (full updated state) |
| Validation failure | HTTP 422, structured detail with field-level errors |
| Auth failure | HTTP 403 (wrong role) or HTTP 401 (no/invalid token) |
| Side effects | Persists to `site_config` table; next `GET /home` call uses updated values |

### Schemas

```
HomepageConfigSchema          # response shape for GET and PATCH
  threshold:    int           # ≥ 1
  window_days:  int           # ≥ 1
  max_articles: int           # 1–6 inclusive

HomepageConfigPatchSchema     # request body for PATCH (all fields optional)
  threshold:    int | None    # ≥ 1 if present
  window_days:  int | None    # ≥ 1 if present
  max_articles: int | None    # 1–6 inclusive if present
```

### System defaults (applied in-process when no DB row exists)

| Field | Default |
|-------|---------|
| `threshold` | `5` |
| `window_days` | `60` |
| `max_articles` | `6` |

### DB table: `site_config`

One row per config domain. `domain="homepage"` is the only domain in scope for this story.

| Column | Type | Notes |
|--------|------|-------|
| `id` | integer or uuid | PK, implementation choice — see Open Questions |
| `domain` | varchar, unique | e.g. `"homepage"` |
| `threshold` | integer, not null | |
| `window_days` | integer, not null | |
| `max_articles` | integer, not null | |
| `updated_at` | timestamp with tz | set on insert and every update |

### Side effects on PATCH

- Values are persisted to the `site_config` table (upsert by `domain`).
- US-001's homepage query reads config per-request; no cache invalidation step is required. (Architect to confirm — see Open Questions.)
- No events, webhooks, or background jobs are triggered.

### Error response shape

All error responses follow the existing project convention — `detail` is a dict, not a raw string.

```
HTTP 422: {"detail": {"field": "threshold", "msg": "..."}}
HTTP 403: {"detail": {"msg": "Insufficient permissions"}}
HTTP 401: {"detail": {"msg": "Not authenticated"}}
```

## Non-Functional Requirements

| Category | Requirement |
|----------|-------------|
| Auth | Role must be `"admin"` or `"super_admin"`. `"user"` and `"contributor"` receive HTTP 403. |
| Validation | `threshold` ≥ 1 (integer). `window_days` ≥ 1 (integer). `max_articles` in range 1–6 inclusive (integer). All fields must be integers — floats rejected. |
| Persistence | Values stored in DB table `site_config`. Not in `.env` or `pydantic-settings`. |
| Defaults | When no DB row exists: `threshold=5`, `window_days=60`, `max_articles=6`. Applied in-process on read; no auto-insert on GET. |
| Async | All DB access via `AsyncSession`. No blocking I/O in handlers or service layer. |
| Response time | p95 < 200ms for both GET and PATCH under normal load. |
| Error handling | `HTTPException` with structured `detail` dict — upstream DB errors must not leak as raw strings. |
| Migration | Table created via Alembic migration. No `Base.metadata.create_all` at runtime. |
| Idempotency | PATCH with the same values is safe to call repeatedly — no error, same response. |
| Logging | Config values may appear in INFO-level logs (they are not secrets). Role of caller should be logged at DEBUG. |

## Dependencies

### Stories

- **US-001 (Most Popular query)** — reads `threshold`, `window_days`, and `max_articles` from the `site_config` table that this story creates. US-002 must be deployed before US-001 reaches production; during development, US-001 tests can rely on the hard-coded defaults.

### Backend prereqs

- Existing JWT auth middleware and role-check dependency — reused without modification.
- Alembic migration tooling — already in use in the project; a new migration file is added by this story.
- No new environment variables or `pydantic-settings` fields required.

### Frontend prereqs

None. These endpoints are backend-only; there is no frontend UI story in scope for this epic.

## Out of Scope

- Config history or audit log — no change tracking is required
- Per-user config overrides
- Any config fields beyond `threshold`, `window_days`, and `max_articles`
- Admin UI — API only; frontend integration is a separate story if needed
- Rate limiting on the admin endpoints
- Soft-delete or deactivation of config rows

## Open Questions for Architect

1. **Single typed row vs. key-value pairs:** The story assumes a single typed row per domain (one `site_config` row with explicit columns for `threshold`, `window_days`, `max_articles`). The alternative is a key-value table (one row per setting key, value stored as text/jsonb). Which pattern fits the existing SQLAlchemy conventions better? A typed row is simpler and gives column-level constraints; key-value is more extensible but loses type safety at the DB layer. Decision needed before the migration is written.

2. **Upsert vs. insert + update:** PATCH on a missing row (Scenario 3) needs to create the row. Should this be implemented as a PostgreSQL `INSERT ... ON CONFLICT DO UPDATE` (upsert), or as a separate `SELECT` followed by insert or update? The upsert is atomic and avoids a round-trip; the two-step pattern is more portable but requires care around race conditions.

3. **Cache at the service layer:** US-001's open question asks whether config should be cached with a short TTL to reduce per-request DB load on a high-traffic homepage. If a cache is introduced, PATCH must invalidate it. This story's behavioral contract currently assumes no cache (config read per-request). Architect should resolve this before either story is implemented, since it changes what PATCH's side effects must include.

4. **Table PK type:** Should `site_config.id` be an integer (simpler, fits a static-row table) or a UUID (consistent with the `users` table PK convention)? If the table will always have O(1) rows, integer is sufficient; UUID adds consistency at no real cost.

## Definition of Done

- [ ] `site_config` table exists in the DB via an Alembic migration with columns matching the schema above
- [ ] SQLAlchemy ORM model `SiteConfig` reflects the table with appropriate column types
- [ ] DAO layer provides: `get_homepage_config(db) -> HomepageConfigSchema` (returns defaults if no row) and `upsert_homepage_config(db, patch) -> HomepageConfigSchema`
- [ ] Service layer wraps the DAO and enforces business defaults
- [ ] `GET /admin/site-config/homepage` returns HTTP 200 with current or default values; role check enforced
- [ ] `PATCH /admin/site-config/homepage` returns HTTP 200 with updated full state; partial update works; role check enforced
- [ ] HTTP 422 returned for all invalid field values (threshold < 1, window_days < 1, max_articles < 1 or > 6)
- [ ] HTTP 403 returned for `"user"` and `"contributor"` roles on both endpoints
- [ ] HTTP 401 returned for unauthenticated requests on both endpoints
- [ ] All 11 acceptance scenarios pass via automated tests
- [ ] Open Questions 1–4 resolved and answers reflected in implementation (migration, upsert pattern, cache decision, PK type)
- [ ] Swagger docstrings on both new endpoints are accurate and complete
- [ ] `/pr-review-backend` passes

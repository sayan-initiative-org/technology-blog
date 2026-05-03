# Technology Blog — System Architecture Overview
**Date:** 2026-05-03
**Mode:** Full Feasibility
**Verdict:** GO (reference baseline — describes the system as it exists)

---

## Purpose

This document is the canonical reference for the Technology Blog application's architecture. It captures the system as built so future contributors (and future architecture decisions) can ground themselves without re-reading every file. Update this when adding modules, changing layering, or making cross-cutting decisions.

---

## 1. High-Level Shape

```
┌─────────────────┐     HTTP/JSON     ┌─────────────────┐
│  React SPA      │  ──────────────▶  │  FastAPI        │
│  (Vite + TS)    │  ◀──────────────  │  (Python 3.11+) │
│  TanStack Query │                   │  uvicorn        │
└─────────────────┘                   └────────┬────────┘
                                               │
                                ┌──────────────┼──────────────┐
                                ▼              ▼              ▼
                        ┌────────────┐  ┌────────────┐  ┌────────────┐
                        │  SQLite    │  │ Meilisearch│  │  /data/    │
                        │ (aiosqlite)│  │  (search)  │  │  uploads/  │
                        └────────────┘  └────────────┘  └────────────┘
```

- **Single-process FastAPI app** behind uvicorn. No worker queue, no Redis, no background daemon.
- **SQLite** for transactional data (users, articles, comments, reactions, quarters).
- **Meilisearch** for full-text article search (best-effort; the API degrades gracefully when offline).
- **Local filesystem** at `/data/uploads/` for original uploaded source files (PDF/DOCX/MD).
- **TipTap JSON** stored as a string column on `articles.body_json` is the canonical article body format.

---

## 2. Backend Layering

The backend follows a strict **Router → Service → DAO → Model** separation. DTOs (pydantic schemas) cross every layer boundary outward; SQLAlchemy models stay below the service layer.

```
backend/app/
├── api/
│   ├── deps.py           ── reusable dependencies (db, search, extraction)
│   └── v1/               ── HTTP routers (one per concern)
├── services/             ── business rules, exceptions, mappers
├── dao/                  ── SQLAlchemy queries (no business logic)
├── models/               ── ORM definitions
├── schemas/              ── pydantic request/response DTOs
├── core/                 ── infra (config, db, security, search, rate-limit, …)
├── dependencies.py       ── auth dependencies (require_admin, get_current_user)
└── main.py               ── app factory, CORS, router registration, startup
```

### Layer responsibilities (load-bearing rule)

| Layer | What lives here | What does NOT live here |
|-------|-----------------|--------------------------|
| Router (`api/v1/*.py`) | Validation via DTOs, auth gate, exception → HTTP mapping | Business rules, ORM access |
| Service (`services/*.py`) | Business rules, validation that needs DB lookups, slug logic, audit-log writes, conflict detection | HTTPException, request parsing |
| DAO (`dao/*.py`) | `select()` / `update()` / `delete()` against models, eager-load options | Mapping to DTOs, business rules |
| Model (`models/*.py`) | SQLAlchemy mapped columns + relationships only | Business logic, computed fields |
| Schema (`schemas/*.py`) | pydantic v2 DTOs, field constraints | DB access |

### Mapper helpers

`services/mappers.py` centralizes ORM → schema conversions (`to_card`, `to_admin_response`, `to_admin_comment_schema`, `build_comment_tree`, `reading_time`). Routers should call mappers, not construct schemas directly.

### Exceptions

Domain exceptions live in `services/exceptions.py` (`ArticleNotFound`, `CommentNotFound`, `ConflictError`, `ValidationError`, `InvalidStatus`, `InvalidFile`, `ExtractionFailed`). Routers translate these to `HTTPException` with a structured `{code, message}` detail body.

---

## 3. Routers and Endpoints

All routers are registered under the `/api` prefix in `main.py`.

### Public (no auth)

| Method | Path | Router | Purpose |
|--------|------|--------|---------|
| GET | `/api/home` | `home.py` | 3 home-page sections (latest, popular, curated) |
| GET | `/api/articles/{slug}` | `articles.py` | Published article + related |
| GET | `/api/archive` | `articles.py` | All published articles grouped by quarter |
| GET | `/api/search?q=…` | `search.py` | Meilisearch full-text (rate-limited 30/min/IP) |
| GET | `/api/articles/{id}/reactions` | `reactions.py` | Counts + user's current reaction |
| POST | `/api/articles/{id}/reactions` | `reactions.py` | Upsert/remove reaction (10/hr/session limit, silent) |
| GET | `/api/articles/{id}/comments` | `comments.py` | Approved comments tree |
| POST | `/api/articles/{id}/comments` | `comments.py` | Submit comment (5/day/IP/article, HTML stripped) |

### Auth (`/api/auth`)

| Method | Path | Notes |
|--------|------|-------|
| POST | `/signup` | First user → `role="admin"`; returns `{token, user}` |
| POST | `/login` | Generic 401 on bad creds (no enumeration) |
| GET | `/me` | Decodes JWT → User |
| POST | `/logout` | Stateless ack (client discards token) |

### Admin (`/api/admin`, `require_admin` gate)

| Method | Path | Router |
|--------|------|--------|
| POST | `/upload` | `admin_upload.py` — file → draft article |
| POST | `/articles` | `admin_articles.py` — blank "Untitled" draft |
| GET | `/articles?status=` | List drafts/published |
| GET | `/articles/{id}` | Full admin view |
| PATCH/PUT | `/articles/{id}` | Last-write-wins update |
| POST | `/articles/{id}/publish` | Validates title+summary, assigns quarter, indexes Meilisearch |
| POST | `/articles/{id}/unpublish` | Reverts to draft, removes from index |
| GET | `/comments` | Moderation list (pending-first) |
| GET | `/comments/pending-count` | Badge counter |
| PATCH/POST | `/comments/{id}/approve` | + audit log |
| PATCH/POST | `/comments/{id}/hide` | + audit log |
| DELETE | `/comments/{id}` | Soft-delete (body → `[comment removed]`) + audit log |
| POST | `/comments/{id}/reply` | Author reply (`is_author=True`, `status=approved`, no audit log) |
| GET | `/templates/{format}` | `admin_templates.py` — md/docx/pdf download |

### Auth gate behaviour

`dependencies.require_admin` accepts **either** a JWT issued by `/auth/login` whose user has `role=="admin"` **or** the legacy static `ADMIN_TOKEN` (transition shim). `get_current_user` accepts JWT only.

---

## 4. Data Model

### Tables

| Table | Key fields | Notes |
|-------|-----------|-------|
| `users` | `id`, `email` (unique, indexed), `password_hash`, `role`, `created_at` | bcrypt-hashed (SHA256-prehashed to bypass 72-byte cap) |
| `articles` | `id`, `slug` (unique, indexed), `title`, `summary`, `body_json` (TipTap JSON string), `status`, `reaction_count` (denormalized), `tags` (JSON string), `related_ids` (JSON string), `is_curated_pick`, `source_filename`, `source_file_path`, `quarter_id` (FK), `published_at`, `created_at`, `updated_at` | `body_json` is TipTap doc JSON serialized |
| `quarters` | `id`, `year`, `quarter_number` (1–4), `theme_title`, `created_at` | Auto-created on publish if absent |
| `comments` | `id`, `article_id` (FK), `parent_id` (self-FK), `is_author`, `author_name`, `email` (never returned publicly), `body`, `status` (pending/approved/hidden/deleted), `created_at` | Tree assembled in `mappers.build_comment_tree` |
| `comment_audit_log` | `id`, `comment_id` (FK), `action`, `performed_by`, `performed_at`, `previous_status`, `new_status` | Written for approve/hide/delete only — never for author replies |
| `reactions` | `id`, `article_id` (FK), `session_token` (indexed), `emoji` (`like`\|`clap`\|`celebrate`), `created_at` | Unique on `(article_id, session_token)` — one reaction per anonymous session per article |

### Relationships

- `Article ↔ Quarter` (many-to-one)
- `Article ↔ Comment` (one-to-many, `cascade="all, delete-orphan"`)
- `Article ↔ Reaction` (one-to-many, `cascade="all, delete-orphan"`)
- `Comment ↔ Comment` (self-referential parent/replies via `parent_id`)

### Schema lifecycle

`main.py` calls `Base.metadata.create_all` on startup — there are no Alembic migrations in use yet (alembic is a dependency but unused). For schema changes: either drop the SQLite file in dev, or introduce Alembic before any production deploy.

---

## 5. Core Infrastructure (`app/core/`)

| Module | Responsibility | Key surface |
|--------|---------------|-------------|
| `config.py` | `Settings` via pydantic-settings; reads `.env` | `database_url`, `uploads_dir`, `meilisearch_*`, `admin_token` (required), `cors_origins`, `jwt_secret/algorithm/expires_minutes` |
| `database.py` | Async engine + `AsyncSessionLocal` + `get_db` generator | Auto-commits on success, rolls back on exception |
| `security.py` | bcrypt + JWT helpers | `hash_password`, `verify_password`, `create_access_token`, `decode_access_token`, legacy `verify_admin_token` |
| `extraction.py` | `ExtractionService` ABC + `LocalExtractionService` for `.pdf`, `.docx`, `.md` → `ExtractedDocument(title, body_text, body_paragraphs)` | All sync work runs via `anyio.to_thread.run_sync` |
| `storage.py` | `save_upload(content, ext)` → UUID-named file; `delete_upload(path)` | Resolves uploads dir relative to project root |
| `search.py` | `MeilisearchClient` (httpx-based): `index_article`, `delete_article`, `search`, `ensure_index` | Module-level singleton `meilisearch_client` |
| `rate_limit.py` | `slowapi.Limiter` keyed by remote address | Used by `search.py` (30/min) and `comments.py` (5/day per article) |

### Auth model details

- **JWT:** HS256, payload `{sub: user_id, role, iat, exp}`, default 7-day expiry. Secret loaded from `JWT_SECRET` env var; if blank a dev-only random secret is generated at boot (tokens invalidate on every restart — never deploy without setting it).
- **Password hashing:** Custom `_prepare(password) = base64(sha256(utf8(password)))` → `bcrypt.hashpw`. The pre-hash exists because (a) bcrypt's input is capped at 72 bytes and (b) passlib 1.7.4 is incompatible with bcrypt ≥ 4.1.
- **Admin bootstrap:** the first signup auto-promotes to `role="admin"` (see `auth_service.signup`).

### Rate limits at a glance

| Endpoint | Limit | Reason |
|----------|-------|--------|
| `GET /api/search` | 30/min/IP | Cheap to abuse, expensive on Meilisearch |
| `POST /api/articles/{id}/comments` | 5/day/IP/article | Spam defense |
| `POST /api/articles/{id}/reactions` | 10/hr/session (in-process dict, silent fail) | Prevent reaction spam without UX friction |

---

## 6. Frontend Architecture

### Tech stack

React 18 + TypeScript + Vite. Tailwind CSS + Shadcn UI primitives (Radix-backed). TanStack Query for server state. React Hook Form + Zod for forms. React Router v6 for routing. TipTap v2 for the rich-text editor.

### Directory shape

```
frontend/src/
├── App.tsx                ── route table
├── main.tsx               ── entry; QueryClientProvider, AuthProvider
├── routes/                ── page components (one per route)
│   ├── HomePage / ArticlePage / ArchivePage / SearchPage / NotFound / Login / Signup
│   └── admin/             ── AdminLayout + Upload/Articles/Editor/Moderation pages
├── components/
│   ├── layout/            ── SiteHeader, SiteFooter, AdminNav, UserMenu
│   ├── home/              ── LatestArticles, MostPopular, CuratedPicks
│   ├── article/           ── ArticleBody, ArticleCard, ReactionBar, Comment*, TableOfContents
│   ├── archive/           ── QuarterAccordion
│   ├── admin/             ── DocumentUploader, RichEditor, ArticleMetadataForm, CommentModeration*
│   └── ui/                ── Shadcn primitives (button, avatar, dropdown, separator)
├── hooks/                 ── useArticle, useAuth, useComments, useReaction, useSearch, useSessionToken
├── lib/
│   ├── api.ts             ── single fetch wrapper + per-endpoint helpers
│   ├── queryKeys.ts       ── centralized React Query keys
│   └── utils.ts           ── cn(), formatRelativeTime, formatQuarterLabel
├── schemas/               ── Zod schemas (article, auth, comment, reaction)
└── types/api.ts           ── hand-written TS DTOs mirroring backend
```

### Route map (`App.tsx`)

Public layout (`SiteHeader` + `SiteFooter`):
- `/` → Home
- `/articles/:slug` → Article + comments + reactions
- `/archive` → Quarter accordion
- `/search` → Search results
- `/login`, `/signup` → bare pages

Admin layout (gated):
- `/admin/upload` → DocumentUploader + Download Template buttons
- `/admin/articles` → list with "New Article" + "Upload new"
- `/admin/articles/:id/edit` → TipTap editor + metadata form (auto-save 30s, last-write-wins)
- `/admin/moderation` → CommentModerationPanel

### State conventions

- **Server state** lives in TanStack Query; `queryKeys.ts` is the single source for cache keys. Mutations call `queryClient.invalidateQueries({ queryKey: ... })` rather than manual cache writes.
- **Auth state** (`hooks/useAuth.tsx`) holds `{user, token, isLoading, setSession, clearSession}`. Token persisted in `localStorage` under `admin_token`. `getCurrentUser(token)` runs once on mount to hydrate `user`.
- **Anonymous identity for reactions** lives in `useSessionToken` (random UUID in localStorage) — there is no anonymous account; only a session token to prevent duplicate reactions.
- **Editor state** is local (`useState` in `AdminEditorPage`), pushed to backend via auto-save every 30 s. Last-write-wins via `updated_at` echo and 409 on conflict.

### API contract surface

All HTTP calls go through `lib/api.ts`. The `request<T>()` helper:
- Joins `BASE_URL` (env-aware: `/api` in prod, `http://localhost:9010/api` in dev)
- Sends `Content-Type: application/json` by default
- Parses `{detail: {code, message}}` error bodies → `ApiError(status, message)`

Admin calls add `Authorization: Bearer <token>` from `localStorage`. The upload uses `XMLHttpRequest` (not fetch) so it can report upload progress to the UI.

Backend stores `tags` and `related_ids` as JSON-encoded strings; `parseArticle()` in `api.ts` parses them on every Article response so the frontend always sees real arrays.

---

## 7. Key Cross-Cutting Flows

### Document upload → editor → publish

1. Admin drops a file on `/admin/upload`; `DocumentUploader` validates extension/size and `XHR`-POSTs `/admin/upload` with a Bearer token and progress events.
2. `admin_upload.py` checks magic bytes, calls `upload_service.process_upload`:
   - `storage.save_upload` writes the file under `data/uploads/<uuid>.<ext>`.
   - `LocalExtractionService.extract` returns `ExtractedDocument(title, body_text, body_paragraphs)`.
   - `_paragraphs_to_tiptap(title, paragraphs)` builds a TipTap doc JSON (heading-1 + paragraph nodes) and serializes it.
   - `_ensure_unique_slug` prevents collisions; the draft `Article(status="draft", body_json=<json>)` is saved.
3. Frontend redirects to `/admin/articles/{draft_id}/edit`. The editor hydrates from `body_json` and the user edits / sets metadata.
4. Auto-save fires every 30 s via `PUT /admin/articles/{id}`; the payload echoes `updated_at` so the service can detect concurrent writes (409 → toast "stale").
5. "Publish" calls `POST /admin/articles/{id}/publish`; service validates title+summary, sets `status="published"` and `published_at`, ensures a `Quarter` exists for the current Y/Q, and queues `_sync_to_meilisearch` as a `BackgroundTask`.
6. Once published, the article appears on `/`, `/archive`, `/articles/{slug}`, and is indexed for `/search`.

### Comment moderation

1. Anonymous user POSTs `/api/articles/{id}/comments`. Router strips HTML, slowapi rate-limits per IP+article, service inserts `Comment(status="pending")`.
2. Admin sees the new comment in `/admin/moderation`; `pending-count` drives a header badge.
3. Approve/hide/delete each call the service which mutates status and writes a `CommentAuditLog` row. Reply creates a child comment with `is_author=True, status="approved"` (no audit log).
4. Public `GET /comments` returns only approved comments; `mappers.build_comment_tree` nests author replies under their parent.

### Reactions (anonymous, idempotent)

- Frontend generates a session token (UUID) once per browser via `useSessionToken`, stored in `localStorage`.
- POSTing a reaction upserts `Reaction(article_id, session_token, emoji)`; null `reaction_type` removes it. The unique constraint enforces one reaction per session per article.
- An in-process per-session token bucket (10 changes / hour) silently no-ops further changes (UX returns latest counts without error).
- After each change, `articles.reaction_count` is recomputed and updated transactionally so list views can sort by popularity without an aggregation query.

---

## 8. Configuration & Environment

Required env vars (loaded from `.env` via pydantic-settings):

| Var | Default | Notes |
|-----|---------|-------|
| `ADMIN_TOKEN` | — (required) | Legacy static token; still honored by `require_admin` |
| `JWT_SECRET` | random per boot | **Must** be set in any non-dev environment |
| `DATABASE_URL` | `sqlite+aiosqlite:///./data/blog.db` | aiosqlite required for async |
| `UPLOADS_DIR` | `./data/uploads` | Resolved relative to project root |
| `MEILISEARCH_URL` | `http://localhost:7700` | App degrades gracefully if down |
| `MEILISEARCH_API_KEY` | none | Optional |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Add prod origins before deploy |
| `JWT_ALGORITHM` | `HS256` | |
| `JWT_EXPIRES_MINUTES` | `10080` (7d) | |

Frontend env: `VITE_API_URL` (defaults to `/api` in prod, `http://localhost:9010/api` in dev). Vite proxies `/api` → `:9010` in dev (see `vite.config.ts`).

---

## 9. Dependencies (top-level)

**Backend (`pyproject.toml`):** fastapi, uvicorn, sqlalchemy, aiosqlite, greenlet, alembic (unused), pydantic, pydantic-settings, python-multipart, python-docx, pypdf, httpx, slowapi, passlib[bcrypt] (kept for compatibility, not used directly), python-jose[cryptography], bleach (available, not currently invoked), anyio, email-validator. Dev: pytest, pytest-asyncio.

**Frontend (`package.json`):** react 18, react-router-dom 6, @tanstack/react-query 5, react-hook-form, zod, @hookform/resolvers, @tiptap/* (react, starter-kit, code-block, blockquote, heading, image, link, placeholder), tailwindcss + shadcn, radix-ui primitives, lucide-react icons, date-fns, clsx, class-variance-authority, tailwind-merge.

---

## 10. Testing & Tooling

- **Backend tests:** `backend/tests/` with `conftest.py` and `test_auth.py` (pytest + pytest-asyncio). Coverage is currently auth-only — comment/article/reaction services have no tests yet.
- **Frontend tests:** none configured (no Vitest setup, no test files). Adding RTL + Vitest is a known follow-up.
- **Type checking:** backend has no mypy config; frontend runs `tsc --noEmit` as part of `npm run build`.

---

## 11. Known Constraints, Quirks & Gotchas

1. **No migrations** — `Base.metadata.create_all` on startup means schema drift between dev DBs and prod. Add Alembic before the first non-throwaway deploy.
2. **`tags`, `related_ids` are JSON-encoded strings** in SQL and as raw API output. The frontend `parseArticle()` parses them; tests/scripts hitting the API directly must do the same.
3. **`body_json` is a JSON string**, not a JSONB column — TipTap reads/writes the parsed object. Querying inside the body requires JSON1 SQLite functions, which is fine but rarely used.
4. **Admin auth duality** — the legacy static `ADMIN_TOKEN` still works alongside JWT. Removing it is a planned cleanup; until then, do not assume `current_user is not None` inside admin handlers.
5. **In-process reaction rate limit** is per-process — fine on a single uvicorn worker, broken if you scale horizontally. Move to Redis or DB-backed bucket before adding workers.
6. **Meilisearch is optional at runtime** — startup logs a warning if unreachable; search endpoints return 503; publish/unpublish background tasks swallow Meilisearch errors so a publish never fails because search is down.
7. **First user becomes admin** — useful for bootstrap, dangerous in any environment where signup is open. Lock signup or pre-seed an admin in production.
8. **JWT is stateless** — `/logout` is a no-op. Token revocation requires adding a denylist; don't promise instant logout to users without it.
9. **File magic-byte checks are minimal** — `.pdf` requires `%PDF`, `.docx` requires the ZIP `PK\x03\x04` header, `.md` only validates UTF-8. There's no virus scanning; uploads are admin-only so the trust boundary is the admin role.
10. **`session_token` for reactions is unauthenticated** — anyone with a token can spoof another session's reactions. Acceptable for a personal blog, not for any system where reactions are load-bearing.

---

## 12. Where to Make Common Changes

| You want to… | Touch these files |
|--------------|-------------------|
| Add a new public endpoint | New router in `api/v1/`, register in `main.py`, add service + DAO + schema |
| Add an admin endpoint | Same, but include `dependencies=[Depends(require_admin)]` |
| Add a column to `articles` | `models/article.py`, then `schemas/article.py` (Card + Response + Update + Admin), `mappers.py`, frontend `types/api.ts` and any forms |
| Add a new TipTap node type | `components/admin/RichEditor.tsx` (extension list + toolbar) and `components/article/ArticleBody.tsx` (renderer) |
| Change the upload pipeline | `services/upload_service.py` (validation/transform), `core/extraction.py` (per-format extractor) |
| Add a new admin frontend page | New route under `routes/admin/`, register in `App.tsx`, add nav entry in `components/layout/AdminNav.tsx` |
| Tighten or relax a rate limit | `core/rate_limit.py` (limiter) and the `@limiter.limit(...)` decorator on the route |

---

## Recommendation

Treat this document as the **single source of truth** for the system's shape. Every architectural change should:

1. Be discussed via `/application-architect` (a new decision doc in `architecture-reports/`).
2. Update the relevant section of this overview doc in the same PR.
3. Update tests where contracts change (auth, publish flow, comment moderation).

## What Would Trigger a Rewrite of This Doc

- Moving off SQLite to Postgres (changes DAO patterns, requires migrations)
- Splitting the FastAPI process (introducing workers, queues, or websockets)
- Replacing TipTap or moving article body to a structured schema
- Adopting OAuth / removing the legacy `ADMIN_TOKEN`
- Adding an LLM-backed feature (writing assistance, summary generation) — those flows have very different latency, retry, and rate-limit shapes than today's pure CRUD

## Next Step

Reference this document from `CLAUDE.md` (or create one) so every new contributor and every future architect agent reads it first. New decision docs should link the section they touch, e.g. *"this decision changes §4 Data Model and §7 Document upload flow."*

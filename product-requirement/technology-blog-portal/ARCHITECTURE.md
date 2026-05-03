# Architecture Decision Record — Technology Blog Portal

**Project:** technology-blog-portal
**Author:** Sayan
**Date:** 2026-05-02
**Status:** Decided

---

## 1. Tech Stack Summary

| Layer | Technology | Notes |
|---|---|---|
| Frontend | React (SPA) | Static build, served via nginx container |
| Backend | FastAPI (Python 3.11+) | Async throughout; uvicorn ASGI server |
| Database | SQLite via SQLAlchemy async (aiosqlite) | Single file; no Postgres needed at this scale |
| Search | Meilisearch (self-hosted) | ~50MB RAM; single container; indexes title + summary |
| File storage | Local disk — `/data/uploads/` volume | Outside webroot; persisted named Docker volume |
| Rich text editor | TipTap (MIT core) | ProseMirror-based; code block support; keyboard accessible |
| Document extraction | python-docx + pypdf | Wrapped behind `ExtractionService` interface |
| Deployment | Docker Compose on single VM/VPS | Fly.io / Render / Hetzner ~$5–20/mo |

---

## 2. Resolved Architecture Decisions

### ADR-001 — Document Ingestion Pipeline Extensibility

**Decision:** The document ingestion pipeline is wrapped behind an `ExtractionService` interface that abstracts the underlying extraction implementation.

**Rationale:** The EPIC explicitly calls out a future agentic AI chat and AI transformation layer. Hiding `python-docx` and `pypdf` behind a single interface means the calling code never changes when the implementation is swapped or augmented. The extracted output (structured text + metadata) is persisted alongside the original file so a future AI pass has raw material available without re-extraction.

**Trade-offs:**
- Adds a thin abstraction layer for a use case that does not exist yet, but the cost is a single interface definition and one concrete class.
- Future AI transformation services will need to match or extend the interface contract — that is a forward-compatibility constraint worth accepting now.

**Extensibility note:** The interface boundary is exactly where a future AI transformation agent would be injected, replacing or wrapping the local extraction step without touching the upload router or storage layer.

---

### ADR-002 — Search Implementation

**Decision:** Meilisearch is used as a self-hosted search service, indexing article `title` and `summary` fields only.

**Rationale:** SQLite FTS5 would require search logic inside the application layer and does not support typo-tolerance or relevance ranking out of the box. Meilisearch provides instant search, typo-tolerance, and a clean REST API with negligible resource cost (~50MB RAM). Indexing only `title` and `summary` keeps the index small and search results aligned to author-curated intent.

**Trade-offs:**
- An additional container to operate and keep in sync with the database.
- Index synchronisation must happen on every article publish/unpublish — a background task handles this to keep the write path non-blocking.

**Extensibility note:** Meilisearch supports vector/semantic search as a first-class feature. When the AI layer arrives, embedding-based retrieval can be added to the same index without replacing the service.

---

### ADR-003 — Reaction Session Token

**Decision:** A UUID is generated on first page visit, stored in browser `localStorage` with a 30-day expiry timestamp stored alongside it, and sent with every reaction request — no cookie, no PII, no server-side session.

**Rationale:** Reader accounts are explicitly out of scope. The token needs to survive page reload (ruling out in-memory state) and must carry no personal information (ruling out a signed auth token or any email-linked identity). `localStorage` UUID satisfies both constraints and is simpler to reason about than a signed cookie for a single-author personal blog.

**Trade-offs:**
- `localStorage` is per-origin, per-browser, and per-device — a reader switching browsers or devices gets a fresh token and can react again. This is an acceptable false-positive rate for a personal blog.
- Expiry is client-enforced: the client regenerates the UUID after 30 days. The server trusts the token for the reaction window.

**Extensibility note:** Not directly relevant to the AI layer.

---

### ADR-004 — Comment Threading Model

**Decision:** Author replies are stored as comments with `parent_id` referencing the top-level comment and `is_author = true`; threading is capped at one level — no separate replies table.

**Rationale:** A dedicated replies table adds schema complexity and join depth for a threading model that is intentionally shallow. The `parent_id` self-reference on the `comments` table is sufficient for one level, and `is_author` provides the display differentiation (highlighted reply from Sayan) without a role/permission system.

**Trade-offs:**
- The schema cannot represent deeper threading without a breaking change. This is intentional — the product decision caps threading at one level.
- `is_author` is a boolean set server-side via the admin session; it must never be accepted from a public request body.

**Extensibility note:** Not directly relevant to the AI layer.

---

### ADR-005 — Quarter Theme Storage

**Decision:** A separate `quarters` table stores `(id, year, quarter_number, theme_title, created_at)`; articles carry a nullable `quarter_id` foreign key.

**Rationale:** Quarter themes are a first-class concept in the product ("quarterly chapters") and may be queried, listed, and navigated independently. Embedding the theme title as a repeated string on every article row would denormalise editorial intent and make quarterly archive queries awkward. The FK is nullable to allow articles that predate the quarterly system or belong to no quarter.

**Trade-offs:**
- A JOIN is required whenever article data is displayed with quarter context — acceptable at this scale.
- A quarter can exist with no articles (planned but not yet published) — this is correct product behaviour.

**Extensibility note:** Not directly relevant to the AI layer.

---

### ADR-006 — Audit Log Placement

**Decision:** A separate `comment_audit_log` table in the same SQLite database records every moderation action in an append-only pattern.

**Rationale:** Mixing audit records with the live `comments` table would either require nullable action columns or make the comments table hard to query. A dedicated table keeps the comment query path clean and makes the audit trail trivially queryable. SQLite is sufficient — the expected write rate is single-digit actions per day.

**Trade-offs:**
- Audit records are in the same file as live data; a backup strategy must cover both together (which it naturally does for a single SQLite file).
- No separate audit database or log-shipper is needed at this scale, reducing operational surface area.

**Extensibility note:** Not directly relevant to the AI layer.

---

### ADR-007 — Rich Text Editor

**Decision:** TipTap (MIT-licensed core) is used as the admin rich text editor.

**Rationale:** TipTap is ProseMirror-based, giving access to a mature, well-tested document model. The MIT-licensed core covers all required v1 formatting needs (headings, lists, code blocks, links). It is keyboard accessible out of the box and has an extension API that is well documented.

**Trade-offs:**
- Advanced extensions (collaborative editing, AI inline tools) are commercial in TipTap Pro — but the MIT core is sufficient for v1 and the extension API is compatible with custom open-source extensions.
- ProseMirror's learning curve applies if custom extensions are needed in the future.

**Extensibility note:** The TipTap extension API is the designed integration point for a future AI inline-edit or suggestion layer — no editor replacement is needed.

---

### ADR-008 — PDF/DOCX Extraction Library

**Decision:** `python-docx` handles DOCX extraction and `pypdf` handles PDF extraction; both are invoked only through the `ExtractionService` interface.

**Rationale:** Both libraries are pure Python, carry no JVM dependency (ruling out Apache POI), and are actively maintained. They run inside the existing `api` or `worker` container with no additional service. The `ExtractionService` interface (see ADR-001) ensures neither library name appears outside the extraction module.

**Trade-offs:**
- `pypdf` extracts text from well-structured PDFs but may produce degraded output for scanned or image-heavy PDFs. This is acceptable for a single author who controls their own source documents.
- No managed extraction service means no per-page API cost, but also no OCR fallback — flagged as a known limitation.

**Extensibility note:** The `ExtractionService` interface is the swap point. A managed service or an AI extraction call replaces the concrete class without touching the upload router.

---

### ADR-009 — File Storage Location

**Decision:** Uploaded files are stored on local disk under `/data/uploads/`, mounted as a named Docker volume outside the webroot, and are retained indefinitely after extraction.

**Rationale:** Object storage (S3/R2) adds egress cost, IAM complexity, and a network dependency for a single-author blog running on a $5–20/mo VPS. A named Docker volume survives container restarts and redeployments. Placing it outside the webroot prevents direct URL access to raw uploads. Files are retained post-extraction for audit and future AI reprocessing.

**Trade-offs:**
- Storage is bounded by the VPS disk — adequate for documents (PDFs and DOCX files are typically <10MB each) and easily monitored.
- Migration to object storage later requires a one-time upload script and an environment variable change in the storage layer — no application logic changes if the storage adapter is properly encapsulated.

**Extensibility note:** Retained source files are the input corpus for any future AI re-transformation or retrieval-augmented generation pipeline.

---

### ADR-010 — Most Popular Counter Strategy

**Decision:** A denormalised `reaction_count` integer column on the `articles` table is incremented or decremented within the same database transaction as the reaction add/change/remove.

**Rationale:** Computing reaction totals via `GROUP BY` on every home page load is wasteful when the home page is the highest-traffic surface and reaction writes are infrequent. A single integer column read requires no aggregation. SQLite's serialised write model makes transactional increment/decrement safe without optimistic locking complexity.

**Trade-offs:**
- The counter can drift from the true aggregate if a transaction fails mid-flight — the decrement/increment must be wrapped atomically with the reaction row change.
- Recounting from source is a straightforward recovery query if drift is ever detected.

**Extensibility note:** Not directly relevant to the AI layer.

---

## 3. Data Model Sketch

```
quarters
  id             PK
  year           INTEGER
  quarter_number INTEGER        (1–4)
  theme_title    TEXT           (nullable)
  created_at     DATETIME

articles
  id             PK
  quarter_id     FK → quarters.id  (nullable)
  title          TEXT
  summary        TEXT
  body_json      TEXT           (TipTap JSON)
  status         TEXT           (draft | published)
  reaction_count INTEGER        (denormalised, default 0)
  tags           TEXT           (JSON array)
  related_ids    TEXT           (JSON array, max 3 article IDs)
  published_at   DATETIME       (nullable)
  created_at     DATETIME
  updated_at     DATETIME

reactions
  id             PK
  article_id     FK → articles.id
  session_token  TEXT           (localStorage UUID)
  emoji          TEXT           (e.g. "👍" | "🔥" | "💡")
  created_at     DATETIME

  UNIQUE (article_id, session_token)

comments
  id             PK
  article_id     FK → articles.id
  parent_id      FK → comments.id   (nullable; max 1 level deep)
  is_author      BOOLEAN            (set server-side only)
  author_name    TEXT               (nullable for author replies)
  body           TEXT
  status         TEXT               (pending | approved | hidden | deleted)
  created_at     DATETIME

comment_audit_log
  id             PK
  comment_id     FK → comments.id
  action         TEXT               (approve | hide | delete | restore)
  performed_by   TEXT               (admin identifier)
  performed_at   DATETIME
  previous_status TEXT
  new_status      TEXT
```

Key relationships:
- `articles.quarter_id` → `quarters.id` (nullable FK)
- `reactions.article_id` → `articles.id`
- `comments.article_id` → `articles.id`
- `comments.parent_id` → `comments.id` (self-referential, nullable, 1 level max)
- `comment_audit_log.comment_id` → `comments.id`

---

## 4. Deployment Shape

All services run on a single VM/VPS via Docker Compose. No orchestration (Kubernetes, Swarm) is needed at this scale.

**Services:**

`frontend` — nginx container serving the React static build. Handles all public routes; proxies `/api/*` to the `api` service. TLS termination handled at the VPS edge (Fly.io/Render proxy or Caddy sidecar on Hetzner).

`api` — FastAPI application running under uvicorn. Handles all `/api/*` routes: article reads, reactions, comment submission, admin upload, admin editor, admin moderation, search proxy. Mounts the `sqlite-data` and `uploads-data` volumes.

`search` — Meilisearch container. Exposes an internal port only — not reachable from the public internet. The `api` service is the only caller. Mounts `meilisearch-data` volume. Memory footprint ~50MB at rest.

`worker` — Optional background task processor (e.g. Celery or a lightweight asyncio worker). Handles document extraction jobs queued from the upload endpoint and Meilisearch index sync on publish/unpublish. Can be disabled in development by running extraction synchronously in the API process. Mounts `sqlite-data` and `uploads-data` volumes.

**Named volumes:**

| Volume | Mounted by | Purpose |
|---|---|---|
| `sqlite-data` | api, worker | SQLite database file |
| `uploads-data` | api, worker | Raw uploaded files under `/data/uploads/` |
| `meilisearch-data` | search | Meilisearch index persistence |

**Networking:** All services on a single internal Docker bridge network. Only `frontend` (port 80/443) is exposed to the host. `api` and `search` are internal only.

---

## 5. Open Questions Resolved

| # | Question (short) | Decision |
|---|---|---|
| 1 | Document ingestion pipeline extensibility for future AI layer | `ExtractionService` interface wraps local libraries; source files retained; AI layer plugs in at the interface boundary (ADR-001, ADR-008, ADR-009) |
| 2 | Search: FTS5 vs Meilisearch vs semantic? | Meilisearch self-hosted, title + summary index; vector search extensible via Meilisearch's native feature (ADR-002) |
| 3 | Reaction session token: localStorage UUID vs signed cookie? | Browser `localStorage` UUID, 30-day client-side expiry, no PII (ADR-003) |
| 4 | Comment identity: `is_author` flag vs separate replies table? | `is_author` boolean + `parent_id` on `comments` table; max 1 level (ADR-004) |
| 5 | Quarter theme: separate table vs metadata on articles? | Separate `quarters` table; articles carry nullable `quarter_id` FK (ADR-005) |
| 6 | Audit log: same DB table or separate log? | Separate `comment_audit_log` table in the same SQLite DB, append-only (ADR-006) |
| 7 | Rich text editor: TipTap vs ProseMirror vs Quill? | TipTap MIT core; ProseMirror-based; keyboard accessible; extensible (ADR-007) |
| 8 | PDF/DOCX extraction library: Apache POI vs pypdf/python-docx vs managed service? | `python-docx` + `pypdf`, pure Python, behind `ExtractionService` interface (ADR-008) |
| 9 | File storage: local disk vs S3/R2? | Local disk `/data/uploads/` named Docker volume; files retained post-extraction (ADR-009) |
| 10 | Most Popular counter: computed on read vs denormalised? | Denormalised `reaction_count` on `articles`, updated transactionally on each reaction change (ADR-010) |

---

## 6. Next Step

Hand to the frontend designer or engineer to begin implementation. First implementation priorities are **US-002** (article reading experience) and **US-007** (admin document upload and transformation) as P0 stories.

# Template Upload & Editor Flow Architecture
**Date:** 2026-05-03
**Mode:** Full Feasibility
**Verdict:** GO

---

## Decision
Design and implement: (A) downloadable article templates, (B) extraction-to-TipTap conversion on upload, (C) blank-editor "New Article" flow without requiring a file upload.

---

## Constraints in play
- Single-admin blog on FastAPI + React + SQLite (aiosqlite)
- TipTap is the established rich-text editor (already wired to `body_json`)
- Extraction service already handles `.pdf`, `.docx`, `.md` → `ExtractedDocument`
- `body_json` stored as JSON string in SQLite; editor reads/writes TipTap doc JSON
- Small team (1–3 devs); no build pipeline changes wanted

---

## Existing System Snapshot

### Backend
| Layer | Key files | Responsibility |
|-------|-----------|---------------|
| Router | `api/v1/admin_upload.py`, `admin_articles.py` | HTTP validation, auth gate |
| Service | `services/upload_service.py`, `article_service.py` | Business logic, slug generation, publish |
| DAO | `dao/article_dao.py` | SQLAlchemy CRUD |
| Core | `core/extraction.py`, `core/storage.py`, `core/search.py` | File I/O, Meilisearch sync |
| Model | `models/article.py` | `Article` + `Quarter` ORM |
| Schema | `schemas/article.py` | Pydantic DTOs (`ArticleAdminResponse`, `ArticleUpdateSchema`) |

**Upload flow today:**
1. `POST /upload` → validate extension + magic bytes → save to `data/uploads/` → extract → create `Article(body_json=None)` → return `{draft_id}`
2. Frontend redirects to `/admin/articles/:id/edit` → editor opens on empty document

**Gap:** `body_json` is always `None` after upload; extracted paragraphs are discarded.

### Frontend
| Route | Component | Notes |
|-------|-----------|-------|
| `/admin/upload` | `AdminUploadPage` → `DocumentUploader` | Drag-drop, progress, redirects on success |
| `/admin/articles/:id/edit` | `AdminEditorPage` → `RichEditor` + `ArticleMetadataForm` | TipTap, auto-save (30s), publish/unpublish |
| `/admin/articles` | `AdminArticlesPage` | Article list; no "New Article" button |

**Gap:** No "New Article" entry point; editor requires an existing article ID.

---

## Options Considered

### Gap B — Extraction → TipTap JSON

#### Option B1: Convert in `upload_service` (chosen)
- Shape: After extraction, map `body_paragraphs` → TipTap doc JSON in `process_upload`; serialize to string and set `article.body_json`
- Pros: Zero new files; no API contract changes; editor hydrates correctly on first load
- Cons: Paragraphs only — heading/code-block structure from DOCX not preserved (acceptable for v1)
- Fits constraints: Yes

#### Option B2: Convert in extraction service
- Shape: `ExtractedDocument` grows a `body_json` field; each extractor emits TipTap JSON
- Pros: Richer fidelity (DOCX headings → TipTap heading nodes)
- Cons: Extraction layer takes on a TipTap schema dependency; harder to test
- Fits constraints: Partial — adds complexity

**Decision: B1.** Conversion lives in `upload_service`; extraction stays format-agnostic.

### Gap C — New Article without upload

#### Option C1: Create draft on "New Article" click (chosen)
- Shape: `POST /admin/articles` → creates `Article(title="Untitled", body_json=None, status="draft")` → returns `{id}` → frontend navigates to editor
- Pros: One endpoint, one button; consistent with upload flow (both land at editor)
- Cons: Creates a DB row on every click; orphan drafts if never saved
- Fits constraints: Yes — SQLite is cheap; orphans are harmless at this scale

#### Option C2: Client-side draft, persist on first save
- Shape: Editor opens with no article ID; `POST /admin/articles` fires on first "Save Draft"
- Pros: No orphan rows
- Cons: Editor logic needs two modes (new vs existing); URL doesn't update until first save; more state to manage
- Fits constraints: Partial — adds frontend complexity

**Decision: C1.** Simpler, consistent, acceptable at this scale.

### Gap A — Template downloads

#### Option A1: Static files served via FastAPI endpoint (chosen)
- Shape: Template files stored at `backend/templates/{format}.{ext}`; `GET /admin/templates/{format}` streams the file; admin-gated
- Pros: Files live in repo; versioned; easy to update
- Cons: Adds 3 binary/text files to repo
- Fits constraints: Yes

#### Option A2: Generate templates on the fly
- Shape: Backend generates DOCX/PDF in memory on each request
- Pros: Always reflects latest schema
- Cons: Requires `python-docx` / PDF generation at serve time; complexity not justified
- Fits constraints: No — over-engineered

**Decision: A1.** Static files, admin-gated endpoint.

---

## Recommendation

Implement all three gaps in order B → C → A (highest value first). B unblocks the core upload-to-preview flow. C makes the editor a first-class authoring tool independent of upload. A adds template discovery, which is the lightest lift.

All three fit within the existing Router → Service → DAO layering with no schema migrations.

---

## What Would Change This

- If DOCX heading fidelity matters → upgrade to B2 (extraction emits TipTap JSON directly)
- If orphan draft rows become a concern at scale → switch to C2 (client-side draft, persist on save)
- If templates need versioning or per-user customization → move templates to DB + admin CRUD UI

---

## Implementation Plan

### B — Extraction → TipTap JSON (`upload_service.py`)
1. Add `_paragraphs_to_tiptap(title, paragraphs) -> str` helper in `upload_service.py`
2. TipTap doc format: `{type:"doc", content:[{type:"heading",attrs:{level:1},content:[{type:"text",text:title}]}, ...paragraph nodes]}`
3. Set `article.body_json = _paragraphs_to_tiptap(title, extracted.body_paragraphs)` before `article_dao.save`

### C — New Article endpoint
1. `POST /admin/articles` in `admin_articles.py` router → calls `article_service.admin_create_empty()` → returns `ArticleAdminResponse`
2. `admin_create_empty` in `article_service.py` → creates `Article(title="Untitled", slug=<unique>, body_json=None, status="draft")`
3. Frontend: add "New Article" button in `AdminArticlesPage` → `POST /admin/articles` → navigate to `/admin/articles/:id/edit`

### A — Template downloads
1. Create `backend/templates/article-template.md`, `article-template.docx`, `article-template.pdf`
2. `GET /admin/templates/{format}` in a new `admin_templates.py` router → serve file via `FileResponse`; admin-gated
3. Frontend Upload page: add "Download Template" section above `DocumentUploader` with 3 download buttons

---

## Next Step
Hand off to `backend-engineer` for B and C backend changes, then `frontend-engineer` for C button and A download UI.

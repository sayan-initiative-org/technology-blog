# Decision: Backend Layered Architecture

## Decision
Adopt a traditional 4-layer backend design: Router → Service → DAO → Model, with Pydantic schemas as DTOs and `core/` for pure infrastructure utilities.

---

## Constraints in play
- Existing code has queries embedded in routers — refactor must be additive (new modules go into new directories; existing routers migrated module-by-module).
- Small team: layers must be thin and obvious, not ceremonial.
- New entities from the PostgreSQL layer design (Document, User, RefinementLog, AIContent, AuditLog) will be built green-field following this pattern from the start.

---

## Layer responsibilities

### `api/v1/*.py` — Router (Controller)
- HTTP only: parse path/query params, validate request body via schema, return response schema.
- No DB calls. No business logic. No ORM imports.
- Calls one service method per endpoint.
- Handles HTTP errors (`HTTPException`) based on service exceptions.

### `services/*.py` — Service
- Owns business logic: publish flow, reaction count sync, AI suggestion dispatch, audit log writes.
- Calls one or more DAO methods. Coordinates transactions.
- Raises domain exceptions (not HTTP exceptions) — router translates these.
- One file per domain: `article_service.py`, `document_service.py`, `comment_service.py`, etc.

### `dao/*.py` — Data Access Object
- All SQLAlchemy queries live here. Nothing else.
- Methods are async, accept `AsyncSession` as first arg.
- Returns ORM model instances or `None`. Never raises HTTP exceptions.
- One file per model: `article_dao.py`, `document_dao.py`, `user_dao.py`, etc.

### `models/*.py` — ORM Models
- SQLAlchemy `DeclarativeBase` table definitions only.
- No business logic, no query methods.

### `schemas/*.py` — DTOs
- Pydantic v2 models for request bodies, response shapes, and internal data transfer.
- Split into `Request` and `Response` schemas per domain where shapes differ.
- No ORM imports. Use `model_config = ConfigDict(from_attributes=True)` for ORM → schema mapping.

### `core/*.py` — Infrastructure utilities
- `database.py` — engine, session factory, `Base`
- `config.py` — settings
- `security.py` — password hash, JWT/token verify helpers
- `storage.py` — file upload helpers
- `extraction.py` — document parsing utilities
- `search.py` — full-text search helpers
- No business logic. No DB queries.

---

## File layout (target state)

```
app/
  api/
    v1/
      articles.py        ← thin router, calls article_service
      documents.py
      comments.py
      reactions.py
      users.py
      admin_articles.py
      admin_comments.py
      admin_upload.py
      home.py
      search.py
    deps.py              ← get_db, get_current_user
  services/
    article_service.py
    document_service.py
    comment_service.py
    reaction_service.py
    user_service.py
    ai_service.py        ← refinement logs, ai_content writes
    audit_service.py     ← centralised audit_log writes
  dao/
    article_dao.py
    document_dao.py
    comment_dao.py
    reaction_dao.py
    user_dao.py
    audit_dao.py
  models/
    article.py
    comment.py
    reaction.py
    user.py
    document.py
    refinement_log.py
    ai_content.py
    audit_log.py
  schemas/
    article.py
    comment.py
    reaction.py
    user.py
    document.py
    refinement_log.py
    ai_content.py
    search.py
    auth.py
  core/
    config.py
    database.py
    security.py
    storage.py
    extraction.py
    search.py
  main.py
```

---

## Example flow — GET /articles/{slug}

```
Router (articles.py)
  └─ article_service.get_by_slug(db, slug)
       ├─ article_dao.get_published_by_slug(db, slug) → Article | None
       ├─ raises ArticleNotFound if None
       └─ article_dao.get_by_ids(db, related_ids) → list[Article]
  └─ returns ArticleResponse (schema)
Router raises HTTP 404 if ArticleNotFound
```

---

## Migration approach

- **New modules** (Document, User, AI, Audit): build green-field following this pattern.
- **Existing routers**: migrate one at a time. Extract queries into `dao/`, extract logic into `services/`, thin the router. No big-bang rewrite.
- Priority order: `articles` → `comments` → `reactions` → `admin_*`.

---

## What would change this
- If endpoint logic stays trivially CRUD (one query, no branching), Service can be skipped and Router calls DAO directly — but commit to one or the other per module.
- If a service grows to 300+ lines, split by sub-domain (e.g. `article_publish_service.py` vs `article_query_service.py`).

---

## Next step
Hand to **backend-code-generator** to:
1. Create the `dao/` and `services/` directories with `__init__.py`.
2. Build green-field: `user_dao.py`, `user_service.py`, and the new models (`user.py`, `document.py`, `refinement_log.py`, `ai_content.py`, `audit_log.py`).
3. Generate Alembic migrations for the new tables.
4. Migrate `articles.py` router as the first example of the refactored pattern.

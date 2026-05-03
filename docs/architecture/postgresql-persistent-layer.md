# Decision: PostgreSQL Persistent Layer

## Decision
Design the full persistent layer for the technology blog — documents, articles, users, reactions, comments, AI content, audit logs, and refinement logs — using PostgreSQL via SQLAlchemy async.

---

## Constraints in play
- Existing models already define `articles`, `comments`, `reactions`, `quarters` — new schema must extend, not replace.
- Multi-user: multiple authors/editors with ownership on entities.
- Live editing is auto-save only (no CRDT/OT needed).
- Comments: top-level + one reply level (parent_id already exists in current model).
- Reactions: on articles and on comments only.
- Refinement logs: AI suggestion history per document (prompt, model, response, accepted/rejected).
- AI content table: forward-compatible, payload stored as JSONB.
- Audit log: append-only, covers all significant entity mutations.

---

## Existing schema (keep as-is)

| Table | Notes |
|---|---|
| `quarters` | Groups articles by year/quarter |
| `articles` | Draft + published state, TipTap JSON body, file upload reference |
| `comments` | Threaded (parent_id), moderation status |
| `comment_audit_log` | Narrow audit for comment moderation |
| `reactions` | Per article, per session_token, unique constraint |

---

## New tables to add

### `users`
Multi-author support. Owned by all content entities.

```
id              serial PK
email           text UNIQUE NOT NULL
display_name    text NOT NULL
role            text NOT NULL  -- 'admin' | 'editor' | 'author'
password_hash   text
created_at      timestamptz DEFAULT now()
last_login_at   timestamptz
```

---

### `documents`
The live-editable draft. Article is the published snapshot of a document.

```
id              serial PK
author_id       int FK → users.id
title           text NOT NULL
content         jsonb NOT NULL  -- TipTap/ProseMirror JSON
status          text DEFAULT 'draft'  -- 'draft' | 'published' | 'archived'
article_id      int FK → articles.id UNIQUE NULLABLE  -- set on publish
source_filename text NULLABLE    -- original uploaded filename
source_file_path text NULLABLE   -- UUID path under /data/uploads/
created_at      timestamptz DEFAULT now()
updated_at      timestamptz DEFAULT now()
```

> On publish: copy `content` → `articles.body_json`, set `article_id`, set `articles.status = 'published'`.
> `article_id` is nullable until published; UNIQUE enforces one-to-one after publish.

---

### `document_collaborators` (optional, add when needed)
Who else can edit a document besides the author.

```
document_id     int FK → documents.id
user_id         int FK → users.id
permission      text  -- 'edit' | 'view'
PRIMARY KEY (document_id, user_id)
```

---

### `comment_reactions`
Reactions on comments (separate table from article reactions for clean constraints).

```
id              serial PK
comment_id      int FK → comments.id
session_token   text NOT NULL INDEX
emoji           text NOT NULL  -- 'like' | 'clap' etc.
created_at      timestamptz DEFAULT now()
UNIQUE (comment_id, session_token)
```

---

### `refinement_logs`
AI suggestion history per document.

```
id              serial PK
document_id     int FK → documents.id
user_id         int FK → users.id NULLABLE  -- who triggered it
prompt          text NOT NULL        -- the instruction sent to the model
model           text NOT NULL        -- e.g. 'mistralai/mistral-7b-instruct'
input_text      text NOT NULL        -- the selected/full text sent
response_text   text NOT NULL        -- AI output
accepted        bool NULLABLE        -- null = pending, true = applied, false = dismissed
selection_range jsonb NULLABLE       -- {from, to} in the doc, if inline suggestion
created_at      timestamptz DEFAULT now()
```

---

### `ai_content`
Forward-compatible table for generated summaries, embeddings, SEO metadata, etc.

```
id              serial PK
article_id      int FK → articles.id NULLABLE
document_id     int FK → documents.id NULLABLE
content_type    text NOT NULL  -- 'summary' | 'seo_meta' | 'embedding' | 'tags'
model           text NOT NULL
payload         jsonb NOT NULL  -- flexible per content_type
created_at      timestamptz DEFAULT now()
```

> At least one of `article_id` or `document_id` must be non-null (enforce via CHECK constraint).

---

### `audit_log`
Append-only record of all significant mutations across entities.

```
id              bigserial PK
actor_id        int FK → users.id NULLABLE  -- null = system action
action          text NOT NULL  -- 'create' | 'update' | 'publish' | 'delete' | 'approve' etc.
entity_type     text NOT NULL  -- 'document' | 'article' | 'comment' | 'user' etc.
entity_id       int NOT NULL
diff            jsonb NULLABLE  -- {before, after} for updates
metadata        jsonb NULLABLE  -- extra context (IP, user agent, etc.)
created_at      timestamptz DEFAULT now()
```

> No FKs on `entity_id` — append-only log must survive entity deletion.
> Index on `(entity_type, entity_id)` for per-entity history queries.
> Index on `actor_id` for per-user activity.

---

## Migration plan

1. Add `users` table first (no FKs pointing to it yet).
2. Add `author_id` to `articles` as nullable FK → users (backfill or leave null for existing rows).
3. Add `documents` table with optional `article_id` FK.
4. Migrate `articles.source_filename` / `source_file_path` → `documents` where applicable.
5. Add `comment_reactions`.
6. Add `refinement_logs`, `ai_content`, `audit_log`.
7. (Optional) Deprecate `comment_audit_log` — subsume into `audit_log`, or keep both.

Each step is a separate Alembic migration so rollback is clean.

---

## What would change this

- **Collaborative editing**: if multiple cursors are needed, `documents.content` must move to an operational-transform log (Yjs/Liveblocks) — the current JSONB column becomes a snapshot only.
- **Embeddings at scale**: if `ai_content` stores vector embeddings for RAG, add `pgvector` and a dedicated `document_embeddings` table with an HNSW index.
- **Anonymous reactions**: current `session_token` approach works for anonymous users. If auth-gated reactions are needed, add `user_id FK → users.id` and drop `session_token`.

---

## Next step

Hand to **backend-code-generator** to:
1. Write the new SQLAlchemy models (`user.py`, `document.py`, `refinement_log.py`, `ai_content.py`, `audit_log.py`).
2. Update `article.py` to add `author_id` FK and `document` relationship.
3. Update `reaction.py` to add `comment_reactions` table.
4. Generate Alembic migrations in the correct order.

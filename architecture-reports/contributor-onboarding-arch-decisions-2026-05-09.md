# Contributor Onboarding & Moderation — Architecture Decisions
**Date:** 2026-05-09
**Mode:** Decision Record
**Verdict:** GO

---

## Decision 1: Super-admin role enforcement

**Decision:** Store `role="super_admin"` in the DB; enforce via `require_super_admin` dependency checking `user.role == "super_admin"`.

### Constraints in play
- Singleton super-admin: `sayan.banerjee87@gmail.com`
- `SUPER_ADMIN_EMAIL` loaded from env var
- Existing bootstrap user has `role="admin"` — must not lose access

### Options considered

**Option A — Runtime email check only**
- Shape: `require_super_admin` checks `user.email == settings.super_admin_email` at request time. No DB change.
- Pros: Zero migration, simplest possible.
- Cons: Couples identity to env var at request time; harder to audit; if email ever changes, existing sessions break silently.

**Option B — `role="super_admin"` in DB (chosen)**
- Shape: Add `"super_admin"` as a valid value for `User.role`. Startup auto-promotion sets it on the SUPER_ADMIN_EMAIL row. `require_super_admin` checks `user.role`.
- Pros: Clean role-based model; auditable; survives email changes with a single DB update; consistent with existing role-check patterns.
- Cons: Requires startup hook and Alembic migration for the new role value.

### Recommendation
**Option B.** Role checks belong in the DB, not env vars, for consistency and auditability. The startup hook is idempotent and requires no manual operator step.

### Implementation shape
- Alembic migration: no schema change needed — `role` column is already a free-text `String`. New value `"super_admin"` is valid without a schema migration.
- `app/main.py` startup event: query for user with `email == settings.super_admin_email`; if found and `role != "super_admin"`, set `role = "super_admin"` and commit. Idempotent.
- `app/dependencies.py`: new `require_super_admin` dependency — decodes JWT, loads user, checks `user.role == "super_admin"`. Returns 401 on missing/invalid token, 403 on role mismatch.
- **Existing `require_admin` dependency: unchanged.** Existing admin routes continue to work. The bootstrap user (now `role="super_admin"`) will fail `require_admin` checks — a one-time fix is needed: update `require_admin` to also accept `role="super_admin"`, OR update existing admin routes to use `require_super_admin`. Recommend the latter — cleaner separation.

### What would change this
- If multiple admins are needed in future, extend to a `roles` many-to-many table — but that's a future epic.

---

## Decision 2: `author_id` on Article

**Decision:** Add `author_id` as a **nullable FK** to `users.id`. Existing admin-authored articles stay `NULL`. Contributor articles always have `author_id` set.

### Options considered

**Option A — Nullable FK, NULL for existing (chosen)**
- Pros: Simple migration (one `ALTER TABLE`), no data backfill risk, clear semantic distinction (NULL = admin-authored, UUID = contributor-authored).
- Cons: Query logic must handle NULL (e.g. `WHERE author_id IS NULL OR author_id = X`).

**Option B — Backfill with super-admin user ID**
- Pros: Consistent data model, simpler queries.
- Cons: Requires knowing the super-admin's UUID at migration time; env-var-dependent migration is fragile.

**Option C — Sentinel string**
- Rejected: Mixes types in a FK column. Not acceptable.

### Recommendation
**Option A.** NULL is semantically correct for admin-authored articles. Query impact is minimal — contributor endpoints always filter `WHERE author_id = current_user.id`, so NULL rows are naturally excluded.

### Implementation shape
- Alembic migration: `ALTER TABLE articles ADD COLUMN author_id VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL`.
- `Article` model: `author_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)`.
- On contributor article create: `article.author_id = current_user.id` — always set, never null.
- On account deletion: `SELECT * FROM articles WHERE author_id = :user_id AND status = 'published'` → set `status = "draft"` (unpublish) synchronously before deleting the user.

### What would change this
- If public author profile pages are added in v2, a NOT NULL constraint with backfill becomes worth it. Defer.

---

## Decision 3: `must_change_password` flag location

**Decision:** Encode `must_change_password` in the **JWT claims**. No extra DB call in the dependency.

### Options considered

**Option A — JWT claims (chosen)**
- Shape: `create_access_token` includes `"mcp": True/False` in the payload. `require_contributor` decodes the claim. New JWT issued after password change with `"mcp": False`.
- Pros: No extra DB round-trip on every contributor request; consistent with existing stateless JWT pattern.
- Cons: Old JWT with `"mcp": True` remains technically valid until expiry — but TTL is 7 days and forced change happens on first login, so the window is negligible.

**Option B — DB column, checked per request**
- Pros: Always fresh.
- Cons: Adds a DB call to every contributor endpoint — unnecessary overhead for a one-time flag.

### Recommendation
**Option A.** Stateless JWT is already the pattern here. Encoding a boolean claim is idiomatic. The stale-token window is acceptable for a 72h single-use credential.

### Implementation shape
- `app/core/security.py`: `create_access_token(user_id, role, must_change_password=False)` — add `mcp` claim.
- `app/api/v1/auth.py` login endpoint: pass `must_change_password=user.must_change_password` to token creation.
- `app/dependencies.py` `require_contributor`: decode JWT, check `payload["role"] == "contributor"`, check `payload.get("mcp", False) == False` (except on the change-password route).
- After password change (US-006b): re-issue JWT with `mcp=False`.

---

## Decision 4: Temp password format

**Decision:** **8-character uppercase + digit PIN** (e.g. `X7K2P9QA`).

### Rationale
Super-admin sends credentials manually out-of-band (no automated email). The recipient types or pastes the password on first login. An 8-char uppercase+digit PIN is:
- Easy to read aloud or type from a screenshot
- Hard enough for a 72h single-use credential (36^8 ≈ 2.8 trillion combinations)
- Unambiguous (no lowercase/uppercase confusion, no `0` vs `O`)

### Implementation shape
```python
import random, string

def generate_temp_password() -> str:
    alphabet = string.ascii_uppercase + string.digits
    # Remove ambiguous chars
    alphabet = alphabet.translate(str.maketrans('', '', 'O0I1'))
    return ''.join(random.SystemRandom().choices(alphabet, k=8))
```
- Store bcrypt hash of the plain password in `User.password_hash`.
- Return plain password once in the approve API response body (`{"temp_password": "..."}`).
- Never log the plain password.

---

## Decision 5: Super-admin seeding mechanism

**Decision:** **Startup auto-promotion** in `app/main.py`.

### Implementation shape
```python
@app.on_event("startup")
async def promote_super_admin():
    async with AsyncSessionLocal() as db:
        user = await user_dao.get_by_email(db, settings.super_admin_email)
        if user and user.role != "super_admin":
            user.role = "super_admin"
            await db.commit()
```
- Idempotent: runs on every startup, only changes if role is not already `"super_admin"`.
- Safe: if `SUPER_ADMIN_EMAIL` user doesn't exist yet (first deploy before signup), the hook is a no-op.
- No manual operator step required.

---

## New fields required on `User` model

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `must_change_password` | `bool` | `False` | Set `True` on contributor provisioning |
| `temp_password_expires_at` | `datetime \| None` | `None` | Set to `now + 72h` on provisioning; cleared after password change |

Alembic migration needed for both fields.

---

## New fields required on `Article` model

| Field | Type | Default | Notes |
|-------|------|---------|-------|
| `author_id` | `str \| None` | `None` | FK to `users.id`, `ON DELETE SET NULL` |
| `revision_notes` | `str \| None` | `None` | Plain text, max 2000 chars, overwritten on each revision request |

---

## New model required: `ContributorApplication`

| Field | Type | Notes |
|-------|------|-------|
| `id` | `str (UUID)` | PK |
| `name` | `str` | Applicant name |
| `email` | `str` | Lowercased, indexed |
| `bio` | `str` | 50–500 chars |
| `reason` | `str` | 50–1000 chars |
| `links` | `str` | JSON array string (≤3 URLs) |
| `sample_url` | `str \| None` | Optional |
| `status` | `str` | `pending` / `approved` / `rejected` |
| `approved_at` | `datetime \| None` | Set on approval |
| `rejected_at` | `datetime \| None` | Set on rejection; used for 60-day cooldown |
| `created_at` | `datetime` | Auto |

---

## Next step

Hand to `/backend-code-generator` in this order:

1. **Alembic migrations** — `User` new fields, `Article` new fields + `author_id` FK, new `ContributorApplication` table
2. **US-012** — `require_super_admin` + `require_contributor` dependencies + startup promotion hook
3. **US-002** — Signup application API
4. **US-004 + US-005** — Approve/reject + provisioning
5. **US-009** — Contributor article CRUD
6. **US-011** — Admin approve/revisions
7. **US-006b** — Password change API

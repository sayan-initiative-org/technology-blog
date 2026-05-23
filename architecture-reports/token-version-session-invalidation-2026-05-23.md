# Token Version Session Invalidation — Architecture Decisions
**Date:** 2026-05-23
**Mode:** Full Feasibility
**Verdict:** GO

---

## Context

EPIC-003 (User Profile & Password Change) adds a voluntary password-change endpoint for admin/super_admin roles. The product decision requires all other active sessions to be invalidated on password change. The existing auth stack is custom JWT + bcrypt, stateless — no session store exists.

Three architecture decisions were open before implementation could begin.

---

## Decision 1 — `tv` claim validation: global vs opt-in

**Decision:** Add `token_version` (`tv`) validation **globally** in `get_current_user` (`backend/app/dependencies.py:56`).

### Options considered

**Option A: Global (in `get_current_user`)**
- Shape: one added line — `if payload.get("tv", 0) < user.token_version: raise _UNAUTHORIZED`
- Pros: every route protected automatically; no per-route memory burden; consistent
- Cons: adds one integer comparison per authenticated request (negligible)
- Fits constraints: Yes

**Option B: Opt-in new dependency**
- Shape: new `require_tv_user` dep; routes opt in
- Pros: surgical rollout
- Cons: every future route author must remember to use it — silent foot-gun; two deps doing the same base job

### Recommendation
**Option A.** All routes already use `get_current_user`. A single line there protects all existing and future routes with zero per-route burden. The opt-in approach creates a maintenance hazard on a small team.

### Implementation
```python
# In get_current_user, after user is resolved:
if payload.get("tv", 0) < user.token_version:
    raise _UNAUTHORIZED
```

---

## Decision 2 — Migration safety for `token_version` column

**Decision:** Zero-downtime migration — **no maintenance window required**.

### Migration
```sql
ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0;
```

### Safety analysis
- `DEFAULT 0` → existing rows get `token_version = 0` atomically; no backfill needed
- Existing JWTs have no `tv` claim → `payload.get("tv", 0)` returns 0 → `0 < 0` is `False` → request succeeds
- No session disruption during rolling deploy
- Race window: a user changing password *during* the deploy (between migration and new code) would get a `token_version = 1` in DB but a JWT without `tv`. Their next request would fail with 401, prompting re-login. Acceptable for a low-traffic blog.

### Migration file
Next file: `backend/alembic/versions/0006_token_version.py`

---

## Decision 3 — `AsyncSession + flush()` atomicity

**Decision:** `flush()` inside the existing session is **sufficient** — no explicit `BEGIN/COMMIT` needed.

### Analysis
- FastAPI-SQLAlchemy async sessions use `autocommit=False` by default — every request is already inside a transaction
- `flush()` sends SQL to the DB engine but does not commit; the session middleware commits at request end
- `password_hash` and `token_version` are both written via `user_dao.update_password` in the same `flush()` call → same transaction → atomic, no partial state possible
- The existing `AsyncSession + flush()` pattern (established in `user_dao.py`) is correct and sufficient

---

## Constraints in play
- Stateless JWT — no server-side session store to invalidate directly
- Small team — avoid per-route maintenance burden
- Postgres (confirmed by `0002_postgres_fts_index.py`) — `ADD COLUMN ... DEFAULT` is metadata-only, safe on live tables
- Low traffic — sub-second race window on deploy is acceptable

---

## What would change this
- If refresh tokens are added later: `token_version` strategy needs revisiting (refresh token could outlive the `tv` increment window)
- If traffic grows to multi-process (multiple Fly.io instances): `flush()` + session-level commit remains correct — no change needed
- If a zero-tolerance policy on the deploy race window is required: add a deploy-time step that rotates all existing tokens by bumping `token_version` to 1 for all users

---

## Next steps
1. **`/backend-code-generator`** — implement:
   - Alembic migration `0006_token_version.py`
   - `create_access_token` gains `token_version: int` param, embeds `tv` claim
   - `user_dao.update_password` gains `token_version` increment
   - `get_current_user` gains `tv` check (one line)
   - New `POST /auth/update-password` endpoint (US-001)
2. **`/frontend-designer`** — resolve 6 open UI questions before US-003/US-004 implementation

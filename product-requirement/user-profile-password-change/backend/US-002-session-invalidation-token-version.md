---
id: US-002
epic: EPIC-user-profile-password-change
title: Session invalidation via token_version on password change
status: draft
priority: P0
estimate: S
created: 2026-05-23
updated: 2026-05-23
depends_on: [US-001]
tags: [security, auth, middleware, backend]
---

# Session Invalidation via token_version on Password Change

## Story
**As a** admin or super_admin user
**I want** all my other active sessions to be invalidated when I change my password
**So that** a compromised session cannot remain active after a credential rotation

## Context
**Epic:** [User Profile & Password Change](../EPIC.md)
**Journey point:** Immediately after a successful password change — any pre-existing JWT issued before the change is rejected on its next authenticated request.
**Why now:** US-001 delivers the password-change endpoint. Without this story, an attacker holding a stolen JWT retains full access indefinitely after the victim rotates their password. The two stories must ship together as a single security unit.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Stale token rejected after password change
- **Given** a user has changed their password, advancing `users.token_version` to N+1 in the database
- **And** the client presents a JWT whose `tv` claim equals N
- **When** any authenticated request is made
- **Then** the server responds HTTP 401 `{"code": "unauthorized", "message": "Invalid or missing token"}`
- **And** the user must re-authenticate to obtain a fresh JWT with `tv = N+1`

### Scenario 2: Current-session token accepted after password change
- **Given** a user has changed their password, advancing `users.token_version` to N+1
- **And** the client presents a JWT whose `tv` claim equals N+1 (issued by the change-password flow itself)
- **When** any authenticated request is made
- **Then** the request proceeds normally with no 401

### Scenario 3: Pre-migration token where password has never been changed
- **Given** `users.token_version = 0` (password never changed since the DB migration)
- **And** the client presents a JWT that has no `tv` claim (issued before the migration)
- **When** any authenticated request is made
- **Then** the absent `tv` claim is treated as `tv = 0`; `0 == 0` passes validation and the request succeeds

### Scenario 4: Pre-migration token after a post-migration password change
- **Given** the user changed their password after the migration, advancing `users.token_version` to 1
- **And** the client presents a JWT that has no `tv` claim (issued before the migration)
- **When** any authenticated request is made
- **Then** the absent `tv` claim is treated as `tv = 0`; `0 < 1` fails validation and the server responds HTTP 401

## Behavioral contract
This story modifies existing components; it does not introduce a new endpoint.

**Component: `get_current_user` dependency**
File: `backend/app/dependencies.py:56`

- **Inputs:**
  - JWT payload claim `tv` (int, optional — absent defaults to `0`)
  - Database field `users.token_version` (int, default `0`)
- **Logic:** if `payload.get("tv", 0) < user.token_version` raise HTTP 401 with `{"code": "unauthorized", "message": "Invalid or missing token"}`; log at INFO level with reason `stale_token_version`
- **Outputs / observable changes:** HTTP 401 on stale token; no change on valid token
- **Side effects:** None — read-only comparison; no DB writes

**Component: `create_access_token`**
File: `backend/app/core/security.py:50`

- **Inputs:** `token_version: int` (value of `user.token_version` at JWT issue time)
- **Outputs / observable changes:** JWT payload gains claim `tv = token_version`
- **Side effects:** None

**Component: `user_dao.update_password`**
File: `backend/app/dao/user_dao.py:56`

- **Inputs:** `user_id`, new `password_hash`
- **Outputs / observable changes:** `users.password_hash` updated; `users.token_version` incremented by 1 — both in the same DB transaction
- **Side effects:** No external calls; transaction commit invalidates all previously issued JWTs for this user

**Component: DB migration**

- **Change:** `ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0`
- **Side effects:** Zero-downtime migration — existing rows receive `token_version = 0`; existing JWTs without a `tv` claim are treated as `tv = 0` and remain valid until the user's first post-migration password change

## Non-functional requirements
- **Performance:** The `tv` validation in `get_current_user` adds ≤ 1 ms to every authenticated request — it is a single integer comparison against an already-loaded user object; no additional DB query is issued.
- **Rate-limit behavior:** This story does not call OpenRouter or any external API; rate-limiting is not applicable.
- **Accessibility:** Pure backend middleware; no UI surface.
- **Error handling:** A stale `tv` must return HTTP 401 with body `{"code": "unauthorized", "message": "Invalid or missing token"}` — indistinguishable to the client from any other 401, but logged server-side at INFO level with `reason=stale_token_version` so ops can distinguish it from auth failures caused by invalid signatures or expired tokens.
- **Atomicity:** The `token_version` increment and `password_hash` update must occur inside a single DB transaction. If the transaction rolls back, neither change is persisted; the old password remains valid and no sessions are invalidated.
- **Offline / degraded:** If the DB is unavailable, `get_current_user` already fails before reaching the `tv` check; behavior is unchanged.
- **Security / privacy:** No PII is written or logged. The `tv` claim is an opaque integer; it does not leak session count or timing information to clients. All routes protected by `get_current_user` are covered automatically — no opt-in required per route.

## Out of scope for this story
- Refresh token strategy — if refresh tokens are introduced later, the `token_version` approach will need revisiting at that time.
- Per-device or per-session granularity — a password change invalidates all sessions globally, not selectively.
- Explicit session listing or revocation UI.
- Application to reader (`role=user`) or contributor roles — covered by separate epics.

## Dependencies
- **Stories:** US-001 must ship first — `token_version` increment is triggered inside the password-change endpoint delivered by US-001.
- **Backend prereqs:**
  - DB migration: `ALTER TABLE users ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0`
  - `create_access_token` updated to accept and embed the `tv` claim (`backend/app/core/security.py:50`)
  - `get_current_user` updated with `tv` validation (`backend/app/dependencies.py:56`)
  - `user_dao.update_password` updated to increment `token_version` atomically (`backend/app/dao/user_dao.py:56`)
- **Frontend prereqs:** _None._ The frontend already handles 401 by redirecting to login; no new handling is required for this specific 401 cause.
- **Data / config:** No new env vars or feature flags required.

## Open questions for architect
1. **Global scope confirmation** — should any authenticated route be exempt from the `tv` validation in `get_current_user`? If so, those routes must be listed explicitly so they can be excluded before this ships.
2. **Single-transaction guarantee** — is the existing `AsyncSession` + `flush()` pattern in `user_dao` sufficient to guarantee atomicity for the combined `password_hash` + `token_version` update, or should the migration and DAO layer prescribe an explicit `BEGIN` / `COMMIT` boundary?
3. **Future refresh-token compatibility** — noted for the architect's backlog: if a refresh-token mechanism is added, the `token_version` strategy will need a compatibility review at that time.

## Open questions for designer
_None._ This is a pure backend story with no UI surface.

## Definition of Done
- [ ] All four acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: `tv` check measured at ≤ 1 ms overhead in a representative load test
- [ ] DB migration applied cleanly on a populated DB with existing users and no downtime
- [ ] `token_version` increment and `password_hash` update confirmed atomic via rollback test
- [ ] Stale-`tv` 401 logs `reason=stale_token_version` at INFO; distinguishable from signature/expiry 401s in log output
- [ ] Pre-migration tokens (no `tv` claim) validated against Scenarios 3 and 4
- [ ] Backend tests cover: happy path (valid `tv`), stale `tv`, absent `tv` with `token_version=0`, absent `tv` with `token_version=1`; `/pr-review-backend` passes
- [ ] No frontend changes required — existing 401 → redirect-to-login flow handles the new rejection transparently
- [ ] OpenAPI schema updated if `create_access_token` signature change surfaces in any documented contract
- [ ] Rate-limit path not applicable — confirmed N/A in QA sign-off
- [ ] Admin or super_admin user can change password and confirm all other browser sessions are rejected on next request, end-to-end on a fresh environment

---
id: US-006b
epic: EPIC-002
title: First-login forced password change (Backend)
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-005]
tags: [contributor, auth, password-change, first-login, backend]
---

# First-Login Forced Password Change (Backend)

## Story
**As a** system
**I want** to validate and apply a contributor's new password on first login
**So that** the temp password is invalidated and must_change_password is cleared

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** Immediately after a contributor's first successful login, before they can access any contributor-restricted route; the contributor holds a valid bearer token but must_change_password=True is set on their account.
**Why now:** A contributor account with must_change_password=True and an unrotated temp password is a security liability. This story closes the window opened by US-005 provisioning — no contributor can reach the dashboard or submit drafts until the temp password is replaced and the flag is cleared. It is on the critical path for P0.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Happy path — password changed successfully
- **Given** an authenticated contributor with must_change_password=True posts POST /api/v1/contributor/change-password with a valid bearer token and a new password that meets all strength rules and differs from the temp password
- **When** the endpoint validates the payload and credential state
- **Then** User.password_hash is updated to the bcrypt hash of the new password, User.must_change_password is set to False, User.temp_password_expires_at is set to NULL, and a new JWT is returned in the response body as {"token": "<new JWT>", "must_change_password": false}

### Scenario 2: Temp password expired at login
- **Given** a contributor attempts POST /auth/login after their temp_password_expires_at timestamp has passed
- **When** the login endpoint checks temp_password_expires_at after successful credential verification
- **Then** the endpoint returns 401 {"code": "temp_password_expired", "message": "Your temporary password has expired — please contact the administrator"} and does not issue a JWT

### Scenario 3: Weak password
- **Given** the contributor posts a new password that fails at least one strength rule (fewer than 8 characters, no uppercase letter, no digit, or no special character)
- **When** the endpoint validates the payload
- **Then** the endpoint returns 422 with a per-field error body: {"field": "new_password", "reason": "<specific failure describing which rule was violated>"}

### Scenario 4: Password reuse
- **Given** the contributor posts a new password that is identical to their current temp password
- **When** bcrypt verify confirms the new password matches the stored password_hash
- **Then** the endpoint returns 422 {"code": "password_reuse", "message": "New password must differ from your temporary password"}

### Scenario 5: Unauthorized
- **Given** the request to POST /api/v1/contributor/change-password carries no bearer token, an expired token, or a token for a non-contributor role
- **When** the endpoint receives the request
- **Then** the endpoint returns 401 {"code": "unauthorized"}

### Scenario 6: Replay after completion
- **Given** a contributor whose must_change_password=False (password already rotated) calls POST /api/v1/contributor/change-password again with a valid bearer token
- **When** the endpoint checks the must_change_password flag
- **Then** the endpoint returns 409 {"code": "password_already_set"}

## Behavioral contract

### POST /api/v1/contributor/change-password

**Auth:** Contributor bearer token required (role="contributor"; any must_change_password state accepted for auth — endpoint itself enforces the 409 guard on False)

**Request body:**

| Field | Type | Required | Validation |
|---|---|---|---|
| new_password | string | Yes | ≥ 8 characters, ≥ 1 uppercase letter, ≥ 1 digit, ≥ 1 special character |

**Response (success):**
200 {"token": "<new JWT>", "must_change_password": false}

**Error responses:**

| HTTP code | Body code field |
|---|---|
| 401 | unauthorized |
| 409 | password_already_set |
| 422 | weak_password (per-field, with reason) / password_reuse |

**Side effects on success:**
- User.password_hash → bcrypt hash of the new password
- User.must_change_password → False
- User.temp_password_expires_at → NULL
- New JWT issued with updated claims; client must discard the old token (old token is not explicitly revoked — stateless)

### POST /auth/login (extension)

**Extension to existing behavior:**
- After credential verification succeeds, check temp_password_expires_at
- If temp_password_expires_at is in the past → return 401 {"code": "temp_password_expired", "message": "Your temporary password has expired — please contact the administrator"}; do not issue a JWT
- If temp_password_expires_at is NULL or in the future → proceed normally and include must_change_password in the response body alongside the existing token and user fields
- The expiry check is performed after credential verification, not before, to prevent timing-based account enumeration

## Non-functional requirements
- **Performance:** p95 response time < 500ms for POST /api/v1/contributor/change-password, including bcrypt hash computation of the new password
- **Rate-limit behavior:** No OpenRouter calls involved; no separate rate-limit beyond the existing auth guard. If the database is unavailable, the endpoint returns 503 and no partial state is written.
- **Accessibility:** Endpoint-only story — no UI. Not applicable.
- **Error handling:** 401 for missing/invalid/expired token; 409 when must_change_password is already False; 422 for weak password (per-field with specific reason) or password reuse. All error bodies use a {"code": "<snake_case_code>"} shape — no generic "validation failed" message is acceptable.
- **Offline / degraded:** If the database transaction fails mid-write, all three fields (password_hash, must_change_password, temp_password_expires_at) remain unchanged — no partial state. The endpoint returns 503.
- **Security / privacy:** New password is never written to any log at any point in the request lifecycle. Password reuse check uses bcrypt verify against the stored hash — not plaintext comparison. New JWT is issued with the same expiry policy as the login JWT (7 days, per existing jwt_expires_minutes config). The temp_password_expires_at check at login is performed after credential verification to prevent timing-based account enumeration. The three field updates (password_hash, must_change_password, temp_password_expires_at) are applied in a single atomic transaction — if the transaction fails, all three fields remain unchanged.

## Out of scope for this story
- Old JWT revocation or denylist — the old token remains technically valid until its expiry; the client is responsible for discarding it
- Password reset flow for forgotten passwords — a separate feature not part of this epic
- Email notification on password change — no email is sent by the system
- Enforcing must_change_password as a route guard on other endpoints — that enforcement is owned by US-006a (UI) and any middleware layer the architect designates

## Dependencies
- **Stories:** US-005 must ship first — must_change_password and temp_password_expires_at fields are introduced by provisioning; US-006a (UI) consumes the must_change_password flag and new JWT returned by this endpoint
- **Backend prereqs:**
  - Existing POST /auth/login — extended to check temp_password_expires_at and include must_change_password in the response body
  - app/core/security.py — bcrypt verify and create_access_token utilities; password strength validation to be centralised here (see open questions)
  - User model — must_change_password (bool, non-null) and temp_password_expires_at (timestamptz, nullable) fields required (introduced in US-005 migration)
- **Frontend prereqs:** None — this is a backend story; US-006a consumes the API
- **Data / config:** No new migrations required beyond US-005; jwt_expires_minutes config must be accessible to the new JWT issuance in this endpoint

## Open questions for architect
1. Is must_change_password encoded in JWT claims? If yes, the new JWT issued here must reflect False so that the US-006a route guard can read it from claims without an additional /me call. If no, the client calls /me after login — simpler JWT but adds a round-trip before the contributor can proceed.
2. Old JWT invalidation — stateless JWT means the old token remains technically valid until expiry after the password change. Is this acceptable, or does the architect want a short-lived temp-password token plus a denylist to close the window?
3. Password strength validation — should the strength rules be centralised in app/core/security.py for reuse across signup and change-password, or defined per-endpoint?

## Open questions for designer
_None. (Backend story — no UI decisions required.)_

## Definition of Done
- [ ] All acceptance scenarios pass (automated where practical)
- [ ] NFRs verified (p95 < 500ms, no password in logs, atomic transaction, bcrypt reuse check)
- [ ] Backend tests: happy path + expired temp password at login + weak password (each failing rule) + password reuse + unauthorized + replay after completion
- [ ] `/pr-review-backend` passes
- [ ] New password confirmed absent from all log output (grep check or log-capture test)
- [ ] POST /auth/login extension covered: must_change_password present in success response; temp_password_expired returned when expiry has passed
- [ ] OpenAPI schema updated for POST /api/v1/contributor/change-password; TypeScript types regenerated if frontend consumes the response shape
- [ ] Atomicity verified: simulate transaction failure mid-write and confirm all three fields remain unchanged
- [ ] Rate-limit path exercised at least once in QA (database unavailable → 503, no partial state)
- [ ] Contributor can complete the first-login password change end-to-end on a fresh environment (with US-006a present)

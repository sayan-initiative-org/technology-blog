---
id: US-001
epic: EPIC-user-profile-password-change
title: Authenticated profile & password-change API (admin/super_admin roles)
status: draft
priority: P0
estimate: M
created: 2026-05-23
updated: 2026-05-23
depends_on: []
tags: [auth, password, admin, super_admin, backend]
---

# Authenticated Profile & Password-Change API (admin/super_admin roles)

## Story
**As a** admin or super_admin user
**I want** a backend endpoint to change my password (requiring my current password)
**So that** I can rotate my credentials without needing admin intervention

## Context
**Epic:** [user-profile-password-change](../EPIC.md)
**Journey point:** Post-login account management — the user is already authenticated and wants to proactively rotate their password.
**Why now:** Admin and super_admin accounts are high-value targets; providing a self-service credential-rotation path reduces dependency on out-of-band admin resets and is a prerequisite for any frontend password-change UI in this epic.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Happy path — valid credentials, compliant new password
- **Given** the user holds a valid JWT with role `admin` or `super_admin`
- **And** `current_password` matches the stored bcrypt hash
- **And** `new_password` is ≥ 8 characters, contains ≥ 1 uppercase letter, ≥ 1 digit, and ≥ 1 special character
- **And** `new_password` is not identical to `current_password`
- **When** `POST /auth/update-password` is called with `{current_password, new_password}`
- **Then** the `password_hash` column in the `users` table is updated to the bcrypt hash of `new_password`
- **And** the `token_version` column in the `users` table is incremented by 1
- **And** a fresh JWT is issued embedding the new `token_version` as the `tv` claim
- **And** the response is HTTP 200 with body `{token: <new_jwt>, user: <UserSchema>, must_change_password: false}`

### Scenario 2: Wrong current password
- **Given** the user holds a valid JWT with role `admin` or `super_admin`
- **And** `current_password` does NOT match the stored bcrypt hash
- **When** `POST /auth/update-password` is called
- **Then** the response is HTTP 400 with body `{code: "wrong_password", message: "Current password is incorrect"}`
- **And** `password_hash` in the `users` table is unchanged
- **And** `token_version` in the `users` table is unchanged

### Scenario 3: Weak new password (schema validation failure)
- **Given** the user holds a valid JWT
- **And** `current_password` is correct
- **And** `new_password` fails one or more validation rules (length, uppercase, digit, special character)
- **When** `POST /auth/update-password` is called
- **Then** the response is HTTP 422 with a FastAPI validation detail body that identifies which rule(s) failed
- **And** `password_hash` in the `users` table is unchanged

### Scenario 4: New password identical to current password
- **Given** the user holds a valid JWT
- **And** `current_password` is correct
- **And** `new_password` equals `current_password`
- **When** `POST /auth/update-password` is called
- **Then** the response is HTTP 400 with body `{code: "same_password", message: "New password must differ from current"}`
- **And** `password_hash` in the `users` table is unchanged

### Scenario 5: Missing or expired JWT
- **Given** the request carries no `Authorization` header, or a JWT that is expired or malformed
- **When** `POST /auth/update-password` is called
- **Then** the response is HTTP 401 with body `{code: "unauthorized", message: <descriptive message>}`

### Scenario 6: Role not permitted
- **Given** the user holds a valid JWT with a role that is NOT `admin` or `super_admin` (e.g. `contributor`)
- **When** `POST /auth/update-password` is called
- **Then** the response is HTTP 403 with body `{code: "forbidden", message: <descriptive message>}`
- **And** `password_hash` in the `users` table is unchanged

### Scenario 7: Rate-limit breach
- **Given** the user has submitted ≥ 5 failed or successful attempts within a 15-minute window
- **When** a further `POST /auth/update-password` is called
- **Then** the response is HTTP 429
- **And** `password_hash` in the `users` table is unchanged

## Behavioral contract
**Endpoint:** `POST /auth/update-password`

**Inputs:**
- Header: `Authorization: Bearer <jwt>` — role must be `admin` or `super_admin`
- Body (JSON):
  - `current_password`: string, 1–200 characters
  - `new_password`: string, 8–200 characters, must satisfy: ≥ 1 uppercase, ≥ 1 digit, ≥ 1 special character

**Outputs / observable changes:**
- `200 OK`: `{token: str, user: UserSchema, must_change_password: false}` — fresh JWT + updated user object
- `400 Bad Request`: `{code: "wrong_password" | "same_password", message: str}`
- `401 Unauthorized`: `{code: "unauthorized", message: str}` — missing, expired, or malformed JWT; or `tv` claim in JWT is less than `user.token_version` (stale token)
- `403 Forbidden`: `{code: "forbidden", message: str}` — authenticated but role not `admin` or `super_admin`
- `422 Unprocessable Entity`: FastAPI validation detail — `new_password` fails pydantic schema rules
- `429 Too Many Requests`: rate-limit envelope consistent with existing `rate_limit.py` responses

**Side effects:**
- `users.password_hash` updated (only on success)
- `users.token_version` incremented by 1 (only on success)
- New JWT issued embedding `tv` = updated `token_version` (only on success)
- Existing JWTs for this user carry the old `tv`; they are not immediately revoked but will be rejected as stale on their next request once middleware validates the `tv` claim against `user.token_version`
- Passwords are never written to application logs at any log level

## Non-functional requirements
- **Performance:** End-to-end response ≤ 500ms at p95 under normal load. The hot path is bcrypt verify + bcrypt hash + 1 DB write; no LLM or external network call is involved.
- **Rate-limit behavior:** Maximum 5 attempts per user (keyed on `user_id`) per 15-minute sliding window, enforced via existing `rate_limit.py`. On breach, return HTTP 429 before any DB read. The counter increments on every attempt regardless of outcome.
- **Accessibility:** Backend-only story — not applicable.
- **Error handling:** All error responses use the existing `{code, message}` envelope. The 422 body uses FastAPI's native validation detail format (consistent with all other pydantic-validated endpoints). Error responses must not include stack traces, internal IDs, or raw SQL messages.
- **Offline / degraded:** If the database is unavailable, the endpoint returns HTTP 503 via the existing FastAPI exception handler; no partial writes occur.
- **Security / privacy:**
  - Passwords must not appear in logs, Sentry events, or any structured telemetry at any verbosity level.
  - Bcrypt hashing follows the existing SHA-256 prehash convention in `backend/app/core/security.py` (current work factor applies).
  - `current_password` and `new_password` request fields must be excluded from request-logging middleware.
  - The `tv` (token_version) claim is embedded in every JWT issued from this endpoint; the `get_current_user` dependency must reject any JWT whose `tv` claim is less than `user.token_version`.
  - The endpoint is accessible only over HTTPS in all non-local environments.

## Out of scope for this story
- Password change for `contributor` role — handled by the existing `/contributor/update-password` endpoint
- Password change for `user` (reader) role — separate epic
- Email address change
- Avatar or profile photo updates
- Two-factor authentication setup or verification
- Forgot-password / password-reset flow (unauthenticated)
- Active session enumeration or explicit session revocation beyond `token_version` increment

## Dependencies
- **Stories:** _None._ This is the foundational story in the epic.
- **Backend prereqs:**
  - DB migration: `token_version INTEGER NOT NULL DEFAULT 0` column added to `users` table. This migration must be deployed before the endpoint goes live; without it the session-invalidation behavior cannot function.
  - `backend/app/dependencies.py` (around line 56): `get_current_user` updated to read the `tv` claim from the JWT payload and compare it against `user.token_version`; mismatch raises HTTP 401.
  - `backend/app/core/security.py` (around line 50): `create_access_token` updated to embed `tv` as a claim in the JWT payload.
  - `backend/app/core/rate_limit.py`: wired to `POST /auth/update-password` with the 5-attempt / 15-minute window policy.
- **Frontend prereqs:** _None._ This story is backend-only; the frontend story depends on this one, not vice versa.
- **Data / config:** No new environment variables required. Bcrypt work factor is read from the existing config; no change needed.

## Open questions for architect
1. Should `token_version` validation be added to the shared `get_current_user` dependency (applying to all routes) or a new opt-in dependency used only on sensitive endpoints? The all-routes approach is safer and prevents stale-token abuse across the entire API, but it means all existing JWTs in the wild will be rejected with a 401 on their next request once `token_version` validation is live, forcing clients to re-authenticate. The opt-in approach is lower impact but leaves other routes exposed to stale tokens indefinitely.
2. Is a zero-downtime rolling deployment safe for the `token_version` migration? The proposed approach is: existing rows default to `token_version = 0`; existing JWTs that predate this change carry no `tv` claim (or `tv = 0` by convention). If middleware treats a missing `tv` claim as `tv = 0`, existing sessions remain valid. Confirm this convention is acceptable or prescribe a deploy window.

## Open questions for designer
_None._ This is a pure backend story with no UI surface.

## Definition of Done
- [ ] All acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: p95 response ≤ 500ms measured under load; passwords absent from all log outputs
- [ ] Backend tests: happy path + wrong password + same password + weak password + unauthorized + forbidden + rate-limit breach; `/pr-review-backend` passes
- [ ] Frontend tests: not applicable for this story
- [ ] OpenAPI schema updated and TypeScript types regenerated from the new `/auth/update-password` route
- [ ] `token_version` DB migration reviewed, tested on a staging DB, and confirmed rollback-safe
- [ ] `get_current_user` dependency updated and existing route behavior regression-tested
- [ ] `create_access_token` updated; JWT inspector confirms `tv` claim present in issued tokens
- [ ] Rate-limit path exercised at least once in QA (5 rapid requests → 429 on the 6th)
- [ ] Persona (admin or super_admin) can change their password end-to-end on a fresh staging environment and confirm the old JWT is rejected on the next request

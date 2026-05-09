---
id: US-012
epic: contributor-onboarding-moderation
title: Role-based access enforcement
domain: Backend
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-002, US-004, US-005, US-006b, US-009, US-011]
tags: [contributor, onboarding, auth, rbac, access-control, backend]
---

# Role-based access enforcement

## Story
**As a** system
**I want** to enforce role boundaries across all new endpoints
**So that** contributors cannot access admin surfaces, super-admin cannot be impersonated, and unauthenticated users are rejected at the gate

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** Cross-cutting gate — applies at the point of every authenticated request across all new contributor and super-admin endpoints introduced in this epic. Sits between request receipt and any business logic execution.
**Why now:** All new endpoints (US-002, US-004, US-005, US-009, US-011) are either partially guarded or awaiting a consistent enforcement layer. Without this story, ad-hoc role checks in route handlers create inconsistent behaviour, untestable paths, and the risk of privilege escalation. This must ship before any new endpoint goes to production.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Super-admin route — wrong role
- **Given** a request to any super-admin endpoint with a valid JWT whose email does not equal SUPER_ADMIN_EMAIL
- **When** the `require_super_admin` dependency runs
- **Then** the request is rejected with 403 and body `{"code": "forbidden"}`

### Scenario 2: Super-admin route — missing token
- **Given** a request to any super-admin endpoint with no bearer token in the Authorization header
- **When** the `require_super_admin` dependency runs
- **Then** the request is rejected with 401 and body `{"code": "unauthorized"}`

### Scenario 3: Contributor route — wrong role
- **Given** a request to any contributor endpoint with a valid JWT whose role is not "contributor" (including a JWT belonging to the super-admin)
- **When** the `require_contributor` dependency runs
- **Then** the request is rejected with 403 and body `{"code": "forbidden"}`

### Scenario 4: Contributor route — must_change_password gate
- **Given** a contributor JWT where must_change_password is True
- **When** that JWT is presented to any contributor endpoint except POST /api/v1/contributor/change-password
- **Then** the request is rejected with 403 and body `{"code": "password_change_required"}`

### Scenario 5: Cross-contributor data isolation
- **Given** contributor A sends a valid request with their JWT to `/api/v1/contributor/articles/{id}` where {id} belongs to contributor B
- **When** the endpoint checks the article's author_id against the current user's id
- **Then** the request is rejected with 403 and body `{"code": "forbidden"}` — not 404, to avoid leaking the existence of the resource

### Scenario 6: Public signup route — no auth required
- **Given** an unauthenticated request to POST /api/v1/contributor-signup
- **When** the endpoint receives the request
- **Then** the request is processed normally with no token inspection and no Authorization header required

### Scenario 7: Legacy ADMIN_TOKEN rejected on new endpoints
- **Given** a request to any new super-admin or contributor endpoint using the static legacy ADMIN_TOKEN as the bearer value
- **When** the `require_super_admin` or `require_contributor` dependency runs
- **Then** the request is rejected with 401 and body `{"code": "unauthorized"}` — the legacy token is never accepted on any new endpoint

## Behavioral contract

**New FastAPI dependencies introduced in `app/dependencies.py`:**

| Dependency | Gates | Behaviour |
|------------|-------|-----------|
| `require_super_admin` | All `/api/v1/admin/contributor-applications/*` and `/api/v1/admin/articles/{id}/approve`, `/request-revisions`, `/regenerate-password` | Decodes JWT; checks `user.email == settings.SUPER_ADMIN_EMAIL`; rejects legacy `ADMIN_TOKEN`; returns 401 on missing or invalid token; returns 403 on email mismatch |
| `require_contributor` | All `/api/v1/contributor/*` except the change-password route, which accepts any contributor regardless of `must_change_password` | Decodes JWT; checks `user.role == "contributor"`; checks `must_change_password == False` except on the change-password route; returns 401 on missing or invalid token; returns 403 on role mismatch or flag set |

**Cross-contributor isolation contract:**
- Enforced at the DAO/service layer, not in the dependency layer
- Every query on Article scoped to a contributor filters `WHERE author_id = current_user.id`
- If `{id}` exists but `author_id != current_user.id`, the response is 403 (not 404)

**Legacy ADMIN_TOKEN contract:**
- The existing `require_admin` dependency retains legacy token support for existing routes only; it is not modified
- `require_super_admin` and `require_contributor` never inspect or accept `settings.admin_token`
- All existing admin routes remain unchanged

**Public endpoint contract:**
- `POST /api/v1/contributor-signup` has no auth dependency applied; no token is inspected at any layer for this route

**Outputs / observable changes:**

| Scenario | HTTP status | Response body |
|----------|-------------|---------------|
| Super-admin: wrong role | 403 | `{"code": "forbidden"}` |
| Super-admin: missing token | 401 | `{"code": "unauthorized"}` |
| Contributor: wrong role | 403 | `{"code": "forbidden"}` |
| Contributor: must_change_password set | 403 | `{"code": "password_change_required"}` |
| Cross-contributor isolation violation | 403 | `{"code": "forbidden"}` |
| Legacy token on new endpoint | 401 | `{"code": "unauthorized"}` |
| Valid token, correct role | — | Request passes through to route handler |

**Side effects:**
- Every 403 response emits a structured log entry containing: `request_id`, `user_id` (if the token was successfully decoded), `endpoint`, and `rejection_reason`
- Every 401 response emits a structured log entry containing: `request_id`, `endpoint`, `rejection_reason` (no `user_id` as the token was absent or invalid)
- No writes to persistent state occur in the dependency layer itself

## Non-functional requirements
- **Performance:** Auth dependency overhead < 10ms p95, covering JWT decode and a single DB user lookup where required.
- **Rate-limit behavior:** Rate limiting is not the responsibility of this story. Dependencies enforce role and identity only; rate-limit middleware (established in US-002) remains upstream and unchanged.
- **Accessibility:** Not applicable — this is a backend enforcement layer with no UI surface.
- **Error handling:** 401 returned on missing, malformed, or expired token. 403 returned on a valid token with wrong role or non-matching email. 403 with code `password_change_required` returned on a contributor token with `must_change_password=True` hitting any contributor route except the change-password route. Response bodies always include a `code` field so calling UI can render the correct message.
- **Offline / degraded:** If the database is unavailable during the user lookup inside the dependency, the endpoint returns 503. Structured logging must still capture the failure with `request_id` and `endpoint`.
- **Security / privacy:** `SUPER_ADMIN_EMAIL` loaded exclusively from env via `settings`; never hardcoded in source. `require_super_admin` and `require_contributor` never inspect `settings.admin_token`. Cross-contributor isolation returns 403 (not 404) to avoid leaking resource existence. No PII written to logs beyond `user_id` (an opaque internal identifier).

## Out of scope for this story
- Migrating existing `role="admin"` accounts — whether the bootstrap first-user is treated as super-admin by email check alone or requires a DB role migration is an architect decision (see open questions)
- Token revocation or a denylist — JWT expiry is the only revocation mechanism in scope
- Multi-admin support or role delegation — a single SUPER_ADMIN_EMAIL env var is the only super-admin identity
- Modifying the existing `require_admin` dependency or any existing admin route behaviour

## Dependencies
- **Stories:** US-005 must ship first (introduces the `must_change_password` field on the User model); US-006b must be confirmed for whether `must_change_password` is encoded in JWT claims (see open questions). US-002, US-004, US-009, US-011 must each import and apply the correct dependency once this story ships.
- **Backend prereqs:** `app/dependencies.py` — `require_super_admin` and `require_contributor` added here; existing `get_current_user` and `require_admin` left unchanged. `app/core/config.py` — `SUPER_ADMIN_EMAIL` added to `Settings`. `app/core/security.py` — JWT decode utility reused with no changes needed.
- **Frontend prereqs:** _None._
- **Data / config:** New env var `SUPER_ADMIN_EMAIL` must be added to `.env.example` and deployment config before any super-admin endpoint is accessible in production.

## Open questions for architect
1. Role taxonomy for existing `role="admin"` accounts: does the bootstrap first-user (currently `role="admin"`) get treated as super-admin by email check alone with no DB migration, or does a one-time migration set `role="super_admin"` in the DB? This determines whether `require_super_admin` checks `user.email` only or `user.role` plus `user.email`.
2. `must_change_password` in JWT claims: if the flag is encoded in the JWT at login time (US-006b), `require_contributor` can check it without an extra DB call; if it is not in the JWT, a second user lookup is required. Architect to decide for consistency with the token design established in US-006b.
3. 403 vs 404 for cross-contributor isolation: 403 is confirmed here — architect to ensure this pattern is applied consistently across all DAO query patterns in the codebase, not only in the endpoints introduced by this epic.

## Open questions for designer
_None. This is a backend story with no UI surface._

## Definition of Done
- [ ] All seven acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: auth dependency overhead confirmed < 10ms p95 under load; 403 structured log entries confirmed to include request_id, user_id (where decoded), endpoint, and rejection_reason
- [ ] Backend tests: each dependency (`require_super_admin`, `require_contributor`) has unit tests covering valid token accepted, wrong role rejected, missing token rejected, legacy token rejected, and expired token rejected; `/pr-review-backend` passes
- [ ] Frontend tests: not applicable for this story
- [ ] OpenAPI schema updated to reflect 401 and 403 response shapes on all new endpoints; TypeScript types regenerated if the frontend consumes these endpoints
- [ ] Cross-contributor isolation exercised in QA: contributor A's JWT cannot access contributor B's article — 403 confirmed, not 404
- [ ] `must_change_password` gate exercised in QA: contributor with flag set is blocked on all routes except change-password; after password change the flag is cleared and access is restored
- [ ] Legacy ADMIN_TOKEN path exercised in QA: static token returns 401 on all new endpoints
- [ ] `SUPER_ADMIN_EMAIL` env var present in `.env.example` and verified in deployment config
- [ ] Persona (super-admin, contributor, unauthenticated visitor) can each complete their respective journey steps end-to-end on a fresh environment without bypassing or circumventing role gates

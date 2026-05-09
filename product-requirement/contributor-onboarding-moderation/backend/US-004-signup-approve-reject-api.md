---
id: US-004
epic: contributor-onboarding-moderation
title: Signup Approve/Reject API
domain: Backend
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-002]
tags: [contributor, onboarding, moderation, api, backend, super-admin]
---

# Signup Approve/Reject API

## Story
**As a** super-admin
**I want** to approve or reject a pending contributor application via API
**So that** the applicant is either provisioned an account or placed on a 60-day cooldown

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** Super-admin moderation gate — after applications have been stored in the pending queue (US-002) and the super-admin has reviewed them via the queue UI (US-003). This is the action endpoint that transitions an application from "pending" to a final decision and triggers downstream provisioning.
**Why now:** The signup queue UI (US-003) has no backend action to call without this endpoint. Approvals that do not result in a provisioned account leave applicants in a permanent pending state. This story closes the loop between review and outcome, making the moderation flow usable end-to-end.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Happy path — approve a pending application
- **Given** the super-admin sends `POST /api/v1/admin/contributor-applications/{id}/approve` with a valid super-admin bearer token
- **When** the identified application exists and has `status="pending"`
- **Then** the application's `status` is set to `"approved"`, `approved_at` is set to the current UTC timestamp
- **And** contributor account provisioning is triggered (as specified in US-005)
- **And** the API returns `200` with body `{"status": "approved"}`

### Scenario 2: Happy path — reject a pending application
- **Given** the super-admin sends `POST /api/v1/admin/contributor-applications/{id}/reject` with a valid super-admin bearer token
- **When** the identified application exists and has `status="pending"`
- **Then** the application's `status` is set to `"rejected"`, `rejected_at` is set to the current UTC timestamp
- **And** the API returns `200` with body `{"status": "rejected"}`

### Scenario 3: Not found — application ID does not exist
- **Given** the `{id}` path parameter does not match any `ContributorApplication` record
- **When** the endpoint receives the request
- **Then** the API returns `404` with body `{"code": "application_not_found"}`

### Scenario 4: Already decided — application is not in pending state
- **Given** the identified application has `status="approved"` or `status="rejected"`
- **When** the endpoint receives the request
- **Then** the API returns `409` with body `{"code": "application_already_decided", "current_status": "<value>"}`
- **And** no state change occurs on the application record

### Scenario 5: Unauthorized — non-super-admin or missing token
- **Given** the caller's bearer token belongs to a user whose email does not match `SUPER_ADMIN_EMAIL`, or the `Authorization` header is absent
- **When** the endpoint receives the request
- **Then** the API returns `403` with body `{"code": "forbidden"}`
- **And** no state change occurs on any record

### Scenario 6: Happy path — list pending applications queue
- **Given** the super-admin sends `GET /api/v1/admin/contributor-applications?status=pending` with a valid super-admin bearer token
- **When** one or more applications with `status="pending"` exist
- **Then** the API returns `200` with an array of application objects sorted by `created_at` descending
- **And** each object includes: `id`, `name`, `email`, `bio`, `reason`, `links`, `sample_url`, `created_at`

## Behavioral contract

**Endpoints:**
- `POST /api/v1/admin/contributor-applications/{id}/approve`
- `POST /api/v1/admin/contributor-applications/{id}/reject`
- `GET /api/v1/admin/contributor-applications?status=pending`

**Auth:** Super-admin bearer token required on all three endpoints. Authorization is enforced by a `require_super_admin` dependency that compares the decoded token's email against `SUPER_ADMIN_EMAIL`. Returns `403` on any mismatch or missing token — no legacy fallback.

**Inputs:**

| Field | Type | Where | Notes |
|-------|------|-------|-------|
| `id` | UUID string | Path parameter | UUID of the target `ContributorApplication` record |
| Request body | — | — | None — approve and reject are intent-only actions; no body is read or required |
| `status` | string | Query parameter (GET only) | Value `"pending"` filters the returned list |

**Outputs / observable changes:**

| Endpoint | Success status | Success body | Error codes |
|----------|---------------|--------------|-------------|
| `POST .../approve` | 200 | `{"status": "approved"}` | 403, 404, 409 |
| `POST .../reject` | 200 | `{"status": "rejected"}` | 403, 404, 409 |
| `GET .../applications?status=pending` | 200 | Array of `{id, name, email, bio, reason, links, sample_url, created_at}` | 403 |

**Side effects — approve:**
- `ContributorApplication.status` → `"approved"`, `approved_at` → current UTC timestamp
- Contributor account provisioning is triggered as specified in US-005 (sync vs async coupling pattern to be decided by architect — see open questions)
- No email is sent from this endpoint; email delivery is the responsibility of US-005

**Side effects — reject:**
- `ContributorApplication.status` → `"rejected"`, `rejected_at` → current UTC timestamp
- No `User` account is created
- No email is sent from this endpoint

**Side effects — GET:**
- Read-only; no state change on any record

## Non-functional requirements
- **Authorization:** All three endpoints require the caller's decoded token email to equal `SUPER_ADMIN_EMAIL` exactly. Any mismatch or missing token returns `403 {"code": "forbidden"}` before any business logic executes.
- **Idempotency:** Approve and reject are intentionally non-idempotent. A second call on an application that is already `"approved"` or `"rejected"` returns `409 {"code": "application_already_decided", "current_status": "<value>"}`, not `200`.
- **Concurrency:** If two approve requests race on the same application, exactly one must succeed and the other must return `409`. This is enforced via a single atomic `UPDATE … WHERE status = 'pending'` at the DB layer — the row-level transition is the source of truth, not an application-layer read-then-write.
- **Performance:** p95 response time < 300ms for approve and reject measured at the application layer. Synchronous provisioning triggered by approve (US-005) may add latency — architect to confirm the acceptable ceiling before implementation (see open questions).
- **Performance:** GET queue p95 < 300ms. Query must use a composite index on `(status, created_at DESC)` to avoid a full table scan as the queue grows.
- **Observability:** Every action (approve, reject, GET) emits a structured log entry containing: `request_id`, `application_id`, `action` (one of `approve` / `reject` / `list`), `super_admin_email`, `outcome` (success code or error code), `duration_ms`.
- **Security / privacy:** Application `id` is a UUID — not a sequential integer; no enumeration risk. Full applicant email must never appear in logs; use the masked form (first 2 characters of local part + `"@"` + domain) consistent with US-002 logging.
- **Error taxonomy:** `409` response body always includes both `code: "application_already_decided"` and `current_status: "<value>"`. `403` body always includes `code: "forbidden"`. `404` body always includes `code: "application_not_found"`.
- **Data integrity:** `approved_at` and `rejected_at` are stored as `timestamptz`. After a decision is recorded, neither field is ever null for that decision type.
- **Accessibility:** Not applicable — this is a JSON API with no UI surface.
- **Offline / degraded:** If the database is unavailable, the endpoint returns `503`. Structured logging must still capture the failure with `request_id` and `duration_ms`.

## Out of scope for this story
- Pagination on the GET queue endpoint — deferred to a later iteration; v1 returns all pending applications in a single response
- Reject reason or notes field on the reject action — the reject endpoint carries no payload; notes are out of scope for the moderation gate in v1
- Bulk approve or reject actions — one decision per request only
- Applicant-facing email on rejection — no email is sent by this endpoint at any point
- Cooldown enforcement at the application level — the 60-day cooldown is read and enforced by US-002 (signup endpoint) on the next application attempt; this story only writes `rejected_at`

## Dependencies
- **Stories:** US-002 must ship first — this story requires the `ContributorApplication` model/table including `status`, `approved_at`, and `rejected_at` fields, which are introduced in US-002
- **Backend prereqs:** `ContributorApplication` model with `status` enum (`pending` / `approved` / `rejected`), `approved_at` (`timestamptz`, nullable), `rejected_at` (`timestamptz`, nullable), introduced in US-002. New `require_super_admin` FastAPI dependency to be added to `app/dependencies.py` — gates all three endpoints by comparing decoded token email to `SUPER_ADMIN_EMAIL`. Existing `app/core/security.py` for token decode and email extraction. `SUPER_ADMIN_EMAIL` env var in `app/core/config.py`.
- **Frontend prereqs:** _None._
- **Data / config:** `SUPER_ADMIN_EMAIL` env var must be set in the deployment environment. No additional env vars required for this story specifically.

## Open questions for architect
1. **Sync vs async provisioning on approve** — Does the approve endpoint call account creation inline (synchronously in the same request), or does it publish an event or enqueue a background task for US-005? This decision affects the p95 latency ceiling for the approve endpoint and the rollback behaviour if provisioning fails mid-request (e.g., should `approved_at` be rolled back if account creation errors?).
2. **Atomic status transition** — Confirm the DB-level `UPDATE … WHERE status = 'pending'` pattern as the mechanism to prevent race conditions on concurrent approve requests. Specifically: should the ORM layer handle this with a `WHERE` clause in the update, or is an explicit row-level lock (`SELECT FOR UPDATE`) preferred?
3. **`require_super_admin` dependency** — Should this be a new FastAPI dependency, or an extension of the existing `require_admin` dependency? The existing `require_admin` accepts a legacy `ADMIN_TOKEN` header; the super-admin check must be email-strict with no legacy fallback. Confirm whether the two can share code without introducing a regression on existing admin-gated endpoints.

## Open questions for designer
_None. This is a backend story with no UI surface._

## Definition of Done
- [ ] All six acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: p95 < 300ms for approve and reject confirmed under representative load; GET queue p95 < 300ms with index in place; masked-email logging confirmed in log output
- [ ] Concurrency test: two simultaneous approve requests on the same application result in exactly one `200` and one `409`
- [ ] Backend tests: happy path approve, happy path reject, happy path GET queue, 404 not found, 409 already decided (both approve and reject branches), 403 unauthorized; `/pr-review-backend` passes
- [ ] Frontend tests: not applicable for this story
- [ ] OpenAPI schema updated to reflect all three endpoints and all response shapes; TypeScript types regenerated if the frontend consumes these endpoints
- [ ] Structured log output verified: `request_id`, `application_id`, `action`, `super_admin_email`, `outcome`, `duration_ms` present on every request
- [ ] Rate-limit path: not applicable for these admin endpoints; confirm no IP rate-limit middleware wraps them
- [ ] Persona (super-admin) can approve and reject applications end-to-end via the queue UI (US-003) calling these endpoints on a fresh environment

---
id: US-002
epic: contributor-onboarding-moderation
title: Signup Application API
domain: Backend
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: []
tags: [contributor, onboarding, signup, api, backend]
---

# Signup Application API

## Story
**As a** system
**I want** to persist contributor signup applications and enforce duplicate/cooldown/rate-limit rules
**So that** the super-admin has a clean, deduplicated queue to review

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** First server-side gate — immediately after the applicant submits the public signup form (US-001). The system decides whether this application is accepted into the pending queue or rejected at the door before any human review occurs.
**Why now:** The signup form (US-001) requires a contract-accurate backend before it can be tested end-to-end. All downstream moderation work (US-003, US-004) depends on applications existing in the database. This is the foundation of the contributor funnel.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Happy path — valid application, no conflicts
- **Given** a POST to `/api/v1/contributor-signup` with valid name, email, bio, and reason (and optionally links and/or sample_url)
- **When** the submitted email has no pending application and no active 60-day cooldown from a prior rejection
- **Then** a ContributorApplication record is created with status="pending" and created_at timestamped to the current UTC time
- **And** the API returns 201 with body `{"status": "pending"}`

### Scenario 2: Duplicate pending — email already in queue
- **Given** the submitted email already has a ContributorApplication record with status="pending"
- **When** the endpoint receives the request
- **Then** no new record is created
- **And** the API returns 409 with body `{"code": "application_pending", "message": "An application for this email is already under review"}`

### Scenario 3: Cooldown active — recently rejected email
- **Given** the submitted email has a ContributorApplication record with status="rejected" and rejected_at within the last 60 days
- **When** the endpoint receives the request
- **Then** no new record is created
- **And** the API returns 409 with body `{"code": "reapplication_cooldown", "eligible_from": "<ISO-8601 date 60 days after rejected_at>", "message": "You may reapply after <eligible_from date>"}`

### Scenario 4: Validation error — missing or malformed field
- **Given** a required field is missing or malformed (e.g. email does not match RFC 5322, bio is fewer than 50 characters)
- **When** the endpoint receives the request
- **Then** no record is created
- **And** the API returns 422 with a per-field error array where each item names the offending field as it appears in the request body

### Scenario 5: Rate limit exceeded — IP over threshold
- **Given** the same IP address has made 5 requests to this endpoint within the current hour-long window
- **When** a 6th request arrives from that IP
- **Then** no record is created
- **And** the API returns 429 with body `{"code": "rate_limit_exceeded", "retry_after": <integer seconds until the window resets>}`

### Scenario 6: Email already registered — active account exists
- **Given** the submitted email belongs to an existing User account with role="contributor" or role="super_admin"
- **When** the endpoint receives the request
- **Then** no record is created
- **And** the API returns 409 with body `{"code": "email_registered", "message": "An account with this email already exists"}`

## Behavioral contract

**Endpoint:** `POST /api/v1/contributor-signup`
**Auth:** None — public endpoint; no token accepted or inspected.

**Request body:**

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| name | string | Yes | 2–100 chars, trimmed |
| email | string | Yes | RFC 5322, max 254 chars, normalized to lowercase before any lookup or insert |
| bio | string | Yes | 50–500 chars |
| reason | string | Yes | 50–1000 chars |
| links | string[] | No | ≤3 items; each must be a valid https:// URL, max 2048 chars per item |
| sample_url | string | No | Valid https:// URL, max 2048 chars |

**Outputs / observable changes:**

| Scenario | HTTP status | Response body |
|----------|-------------|---------------|
| Success | 201 | `{"status": "pending"}` |
| Duplicate pending | 409 | `{"code": "application_pending", "message": "..."}` |
| Cooldown active | 409 | `{"code": "reapplication_cooldown", "eligible_from": "<ISO-8601>", "message": "..."}` |
| Email registered | 409 | `{"code": "email_registered", "message": "..."}` |
| Validation error | 422 | Per-field error array; each element names the offending field |
| Rate limit | 429 | `{"code": "rate_limit_exceeded", "retry_after": <seconds>}` |

**Side effects:**
- On success: creates one ContributorApplication record with fields id, name, email (lowercased), bio, reason, links, sample_url, status="pending", created_at (UTC timestamp); rejected_at is null at creation time
- On every request: emits a structured log entry containing request_id, masked email (first 2 characters + "@" + domain only — never the full local part), outcome code, and duration_ms
- No applicant-facing email is sent
- No User account is created
- links and sample_url values are stored as-is; the server never fetches or renders them (SSRF prevention)

## Non-functional requirements
- **Performance:** p95 response time < 300ms measured at the application layer. No LLM calls; this is a pure DB write with a lookup.
- **Rate-limit behavior:** Maximum 5 requests per IP per hour enforced at middleware/dependency level before any business logic executes. The 429 response body includes retry_after as an integer count of seconds remaining until the current window resets.
- **Accessibility:** Not applicable — this is a JSON API with no UI surface.
- **Error handling:** 409 response body always includes a code field with one of three distinct values (application_pending, reapplication_cooldown, email_registered) so the calling UI can render the correct contextual message. 422 error items name the field as it appears in the request body. 429 includes retry_after.
- **Offline / degraded:** If the database is unavailable, the endpoint returns 503. The response need not include detail beyond HTTP status for this case; structured logging must still capture the failure.
- **Security / privacy:** No authentication required. Email normalized to lowercase before any DB lookup or insert. Full email address never written to logs — masked form only (first 2 chars of local part + "@" + domain). links and sample_url stored as-is; never fetched or rendered server-side.

## Out of scope for this story
- Super-admin notification triggered on new application receipt — explicitly deferred to a later story
- Email delivery or confirmation to the applicant — no email is sent at any point in this story
- Approval or rejection logic — covered by US-004
- Contributor account provisioning — covered by US-005
- Any changes to the User model's role taxonomy — covered by US-012

## Dependencies
- **Stories:** _None._ (US-001 depends on this story; this story has no story-level prerequisite)
- **Backend prereqs:** New ContributorApplication model/table with fields: id, name, email, bio, reason, links, sample_url, status (enum: pending/approved/rejected), rejected_at (nullable timestamp), created_at (UTC timestamp). Rate-limit middleware at `app/core/rate_limit.py` — confirm it supports per-endpoint IP-based limiting before implementation (see open questions).
- **Frontend prereqs:** _None._
- **Data / config:** No new env vars required for this story. Rate-limit threshold (5 req/IP/hour) may be a hardcoded constant or config value — architect to decide.

## Open questions for architect
1. ContributorApplication — new table or extend the User model? Applicants have no account yet; a separate table keeps concerns clean but adds a join on approval. Architect should decide and document the migration strategy before implementation begins.
2. Rate-limit implementation — does the existing `app/core/rate_limit.py` support per-endpoint IP-based configuration, or does this endpoint require its own limiter instance? If the shared limiter is used, confirm that changing its config for this endpoint does not affect other endpoints.
3. Cooldown clock — the 60-day window is calculated from rejected_at on the ContributorApplication record. Confirm that US-004 (Signup Approve/Reject API) sets rejected_at at the moment of rejection and that this field is reliably readable in the lookup performed here.

## Open questions for designer
_None. This is a backend story with no UI surface._

## Definition of Done
- [ ] All six acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: p95 < 300ms confirmed under load, rate-limit path returns correct retry_after value, masked-email logging confirmed in log output
- [ ] Backend tests: happy path + all five error paths (409 duplicate, 409 cooldown, 409 email_registered, 422 validation, 429 rate-limit); `/pr-review-backend` passes
- [ ] Frontend tests: not applicable for this story
- [ ] OpenAPI schema updated to reflect all response shapes; TypeScript types regenerated if the frontend consumes this endpoint
- [ ] Rate-limit path exercised at least once in QA (6th request from same IP within the window)
- [ ] Structured log output verified: request_id, masked email, outcome code, and duration_ms present on every request
- [ ] Persona (unauthenticated visitor via signup form) can complete the full application journey end-to-end on a fresh environment

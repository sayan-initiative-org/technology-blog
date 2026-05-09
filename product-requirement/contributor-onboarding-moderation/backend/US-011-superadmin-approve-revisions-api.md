---
id: US-011
epic: contributor-onboarding-moderation
title: Super-admin Approve/Request-Revisions API
domain: Backend
status: draft
priority: P0
estimate: M
created: 2026-05-08
updated: 2026-05-08
depends_on: [US-004, US-009]
tags: [super-admin, article, approve, revisions, api, backend]
---

# Super-admin Approve/Request-Revisions API

## Story
**As a** super-admin
**I want** to approve or request revisions on a submitted article via API
**So that** articles are published or returned to the contributor with feedback

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** Editorial review phase — after a contributor has submitted an article for review (US-009). The super-admin opens the submission review queue (US-010), reads the article, then either approves it for publication or returns it to the contributor with written feedback. This story provides the three server-side endpoints that power that decision surface.
**Why now:** The submission review queue UI (US-010) has no actionable endpoints until this story ships. Without approve and request-revisions, the editorial loop cannot close — submitted articles accumulate with no path to publication or feedback. This is the final gate in the contributor content funnel before an article is visible to readers.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Approve — happy path
- **Given** the super-admin sends POST `/api/v1/admin/articles/{id}/approve` with a valid super-admin token
- **When** the article exists and has status="submitted"
- **Then** Article.status is set to "published" and Article.published_at is set to the current timestamp (timestamptz)
- **And** the API returns 200 with body `{"status": "published", "published_at": "<ISO-8601>"}`

### Scenario 2: Request revisions — happy path
- **Given** the super-admin sends POST `/api/v1/admin/articles/{id}/request-revisions` with a non-empty plain-text notes field
- **When** the article exists and has status="submitted"
- **Then** Article.status is set to "revisions_requested" and Article.revision_notes is set to the trimmed notes value
- **And** the API returns 200 with body `{"status": "revisions_requested"}`

### Scenario 3: GET submitted queue — happy path
- **Given** the super-admin sends GET `/api/v1/admin/articles?status=submitted` with a valid super-admin token
- **When** submitted articles exist
- **Then** the API returns 200 with an array sorted by updated_at ascending
- **And** each item includes: id, title, status, updated_at, author_id, and contributor_name (joined from the users table on author_id)

### Scenario 4: Article not found
- **Given** the `{id}` path parameter does not match any Article record
- **When** the approve or request-revisions endpoint receives the request
- **Then** the API returns 404 with body `{"code": "article_not_found"}`

### Scenario 5: Wrong status — invalid transition
- **Given** the article has a status other than "submitted" (e.g. "draft", "published", or "revisions_requested")
- **When** the approve or request-revisions endpoint receives the request
- **Then** no status transition occurs
- **And** the API returns 409 with body `{"code": "invalid_status_transition", "current_status": "<current value>"}`

### Scenario 6: Empty or whitespace-only notes
- **Given** the super-admin calls POST `/api/v1/admin/articles/{id}/request-revisions` with an empty or whitespace-only notes field
- **When** the endpoint validates the request payload
- **Then** no data is mutated
- **And** the API returns 422 with body `{"field": "notes", "reason": "Feedback notes are required"}`

### Scenario 7: Unauthorized — missing or non-super-admin token
- **Given** the caller's token does not match SUPER_ADMIN_EMAIL or is missing entirely
- **When** any of the three endpoints receives the request
- **Then** no business logic executes and no data is read or mutated
- **And** the API returns 403 with body `{"code": "forbidden"}`

## Behavioral contract

**Endpoints:**

| Method | Path | Action |
|--------|------|--------|
| GET | /api/v1/admin/articles?status=submitted | List submitted articles |
| POST | /api/v1/admin/articles/{id}/approve | Approve article → publish |
| POST | /api/v1/admin/articles/{id}/request-revisions | Return article with revision notes |

**Auth:** All three endpoints require a valid token whose resolved email matches SUPER_ADMIN_EMAIL (enforced via the require_super_admin dependency introduced in US-004). Returns 403 on any mismatch or absent token.

**Request bodies:**

| Endpoint | Field | Type | Required | Validation |
|----------|-------|------|----------|------------|
| approve | — | — | — | No request body |
| request-revisions | notes | string | Yes | 1–2000 chars; whitespace-only treated as empty; trimmed before storage |

**Response shapes:**

| Endpoint | HTTP status | Response body |
|----------|-------------|---------------|
| GET | 200 | `[{id, title, status, updated_at, author_id, contributor_name}]` sorted by updated_at ascending |
| approve | 200 | `{"status": "published", "published_at": "<ISO-8601>"}` |
| request-revisions | 200 | `{"status": "revisions_requested"}` |
| Not found | 404 | `{"code": "article_not_found"}` |
| Wrong status | 409 | `{"code": "invalid_status_transition", "current_status": "<value>"}` |
| Empty notes | 422 | `{"field": "notes", "reason": "Feedback notes are required"}` |
| Unauthorized | 403 | `{"code": "forbidden"}` |

**Side effects — approve:**
- Article.status → "published"
- Article.published_at → current server timestamp (timestamptz)
- Article.revision_notes is not modified

**Side effects — request-revisions:**
- Article.status → "revisions_requested"
- Article.revision_notes → trimmed notes value (overwrites any previous value; history is out of scope for v1)
- Article.published_at is not modified (remains null)

**Side effects — GET:**
- Read-only; no state is mutated

## Non-functional requirements
- **Performance:** p95 < 300ms for all three endpoints at the application layer. No LLM calls involved. The status filter query on the GET endpoint must use a database index on the status column.
- **Rate-limit behavior:** No per-endpoint rate limit beyond standard platform middleware. Both action endpoints (approve and request-revisions) are non-idempotent — calling either a second time on an already-transitioned article returns 409 invalid_status_transition, not a repeated success.
- **Accessibility:** Not applicable — JSON API with no UI surface.
- **Error handling:** All 409 responses include both code="invalid_status_transition" and current_status so the client can display a contextual message without a follow-up GET. All 422 responses include field and reason. 403 is returned before any business logic executes when the super-admin check fails. 404 is returned when the article ID does not exist.
- **Offline / degraded:** If the database is unavailable, all three endpoints return 503. Structured logging must still capture the failure with request_id and duration_ms.
- **Security / privacy:** All endpoints are gated by require_super_admin before any query executes. The notes field is stored as plain text — no HTML rendering or sanitisation server-side; XSS prevention is a UI concern. revision_notes is trimmed and length-capped at the validation layer before any write reaches the database. Status update and the accompanying field write (published_at or revision_notes) are committed atomically in a single transaction.
- **Observability:** A structured log entry is emitted on every approve and request-revisions call containing: request_id, article_id, action, super_admin_email, outcome, and duration_ms.

## Out of scope for this story
- Hard-reject action — not part of v1; a separate endpoint would be introduced in a future story
- Contributor notification — no email or in-app notification is sent on approve or request-revisions in v1
- Pagination on the GET endpoint — v1 returns all submitted articles; pagination is deferred
- Revision history — repeated request-revisions calls overwrite revision_notes; no audit log of previous notes is kept in v1

## Dependencies
- **Stories:** US-004 (Signup approve/reject API) — the require_super_admin dependency gating all three endpoints is introduced there and must be in place before this story can be wired up. US-009 (Contributor article CRUD) — the "submitted" status written by US-009 is the only valid source state for both action endpoints; revision_notes written here is read back by the contributor list endpoint in US-009. US-010 (Submission review queue UI) — consumes all three endpoints but does not block this story's implementation.
- **Backend prereqs:** Article model must expose status values "published", "revisions_requested", and "submitted"; revision_notes column (plain text, nullable, max 2000 chars); and published_at column (timestamptz, nullable). Existing admin_articles.py router must be extended with these endpoints — not replaced. article_dao.py must support filtered queries by status and a JOIN to the users table for contributor_name.
- **Frontend prereqs:** _None._
- **Data / config:** No new env vars required beyond the existing SUPER_ADMIN_EMAIL used by require_super_admin. A database index on Article.status must exist (expected from US-009 migration); confirm it covers the GET filter before this story ships.

## Open questions for architect
1. GET `/api/v1/admin/articles?status=submitted` — should this extend the existing admin articles list endpoint by adding a status filter query parameter, or be a new dedicated endpoint? The answer determines whether existing callers of the unfiltered list are affected.
2. contributor_name in the GET response — the value requires a JOIN to the users table on author_id; confirm the query pattern (ORM join vs. DAO-level raw query) is consistent with existing conventions in article_dao.py before implementation.
3. revision_notes overwrite on repeated request-revisions calls — confirm that overwrite (not append) is the correct behaviour for v1 and that the absence of a revision history table is acceptable; document the upgrade path if history is required in a future story.

## Open questions for designer
_None. This is a backend story with no UI surface._

## Definition of Done
- [ ] All seven acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: p95 < 300ms confirmed under representative load; atomic transaction verified for both action endpoints; structured log output verified on approve and request-revisions
- [ ] Backend tests: happy path for all three endpoints + all error paths (403 forbidden, 404 not found, 409 invalid transition on each action endpoint, 422 empty notes, 401 unauthenticated); `/pr-review-backend` passes
- [ ] Frontend tests: not applicable for this story
- [ ] OpenAPI schema updated to reflect all three endpoints and all response shapes; TypeScript types regenerated so US-010 consumer can update its client
- [ ] Non-idempotency verified: calling approve or request-revisions twice on an already-transitioned article returns 409 on the second call
- [ ] Structured log output verified for both action endpoints: request_id, article_id, action, super_admin_email, outcome, duration_ms all present
- [ ] GET endpoint returns contributor_name from the users JOIN and results are ordered by updated_at ascending
- [ ] Super-admin can complete the full submitted-to-published and submitted-to-revisions_requested journeys end-to-end on a fresh environment

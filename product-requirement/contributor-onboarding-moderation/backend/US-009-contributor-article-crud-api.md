---
id: US-009
epic: contributor-onboarding-moderation
title: Contributor Article CRUD + Submission API
domain: Backend
status: draft
priority: P0
estimate: L
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-012]
tags: [contributor, article, crud, submission, api, backend]
---

# Contributor Article CRUD + Submission API

## Story
**As a** system
**I want** to manage contributor draft lifecycle (create, read, update, submit, withdraw) server-side
**So that** only valid, scoped operations are permitted and the submission cap is enforced

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** Post-onboarding authoring phase — after a contributor has set their password (US-006b) and landed on their dashboard (US-007). The contributor creates and iterates on drafts here, then submits for editorial review. This is the primary write surface for all contributor-authored content.
**Why now:** The contributor draft authoring UI (US-008) and dashboard (US-007) both depend on these endpoints being contract-accurate before end-to-end testing is possible. The admin approve/revisions flow (US-011) also reads statuses set by this API. This story is the foundation of the contributor content funnel.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Create draft — happy path
- **Given** an authenticated contributor sends POST `/api/v1/contributor/articles` with a valid title and body_json
- **When** the payload passes validation (title 1–200 chars, body_json non-empty)
- **Then** a new Article record is created with status="draft" and author_id set to the authenticated contributor's user ID
- **And** the API returns 201 with body `{id, title, status, author_id, created_at, updated_at}`

### Scenario 2: Update draft — happy path
- **Given** an authenticated contributor sends PATCH `/api/v1/contributor/articles/{id}` with an updated title and/or body_json
- **When** the article exists, belongs to the authenticated contributor, and has status="draft" or status="revisions_requested"
- **Then** the matching fields (title, body_json, updated_at) are persisted
- **And** the API returns 200 with body `{id, title, status, updated_at}`

### Scenario 3: Submit for review — happy path
- **Given** an authenticated contributor sends POST `/api/v1/contributor/articles/{id}/submit`
- **When** the article has status="draft" or status="revisions_requested", title and body_json are non-empty, and the contributor has no other article currently in status="submitted" or status="revisions_requested"
- **Then** the article status transitions to "submitted" atomically
- **And** the API returns 200 with body `{"status": "submitted"}`

### Scenario 4: Withdraw submission — happy path
- **Given** an authenticated contributor sends POST `/api/v1/contributor/articles/{id}/withdraw`
- **When** the article has status="submitted"
- **Then** the article status transitions to "draft"
- **And** the API returns 200 with body `{"status": "draft"}`

### Scenario 5: List own articles — happy path
- **Given** an authenticated contributor sends GET `/api/v1/contributor/articles`
- **When** the request is valid
- **Then** the API returns 200 with an array containing only that contributor's articles, across all statuses, sorted by updated_at descending
- **And** each item includes revision_notes if and only if the article status is "revisions_requested"

### Scenario 6: Submission cap exceeded
- **Given** the authenticated contributor already has one article with status="submitted" or status="revisions_requested"
- **When** they send POST `/api/v1/contributor/articles/{id}/submit` for another draft
- **Then** the status transition does not occur
- **And** the API returns 409 with body `{"code": "active_submission_exists"}`

### Scenario 7: Wrong owner — access to another contributor's article
- **Given** an authenticated contributor sends any request with an `{id}` that belongs to a different contributor's article
- **When** the endpoint checks author_id against the authenticated user's ID
- **Then** no data is read or mutated
- **And** the API returns 403 with body `{"code": "forbidden"}`

### Scenario 8: Invalid status transition
- **Given** an authenticated contributor attempts to submit an article with status="published", or withdraw an article with status="draft"
- **When** the endpoint validates the article's current status against the defined state machine
- **Then** no transition occurs
- **And** the API returns 409 with body `{"code": "invalid_status_transition", "current_status": "<current value>"}`

## Behavioral contract

**Endpoints:**

| Method | Path | Action |
|--------|------|--------|
| POST | /api/v1/contributor/articles | Create draft |
| GET | /api/v1/contributor/articles | List own articles |
| GET | /api/v1/contributor/articles/{id} | Get single article |
| PATCH | /api/v1/contributor/articles/{id} | Update draft |
| POST | /api/v1/contributor/articles/{id}/submit | Submit for review |
| POST | /api/v1/contributor/articles/{id}/withdraw | Withdraw submission |

**Auth:** All endpoints require a valid JWT with role="contributor" and must_change_password=False. Returns 401 if unauthenticated; 403 if role is not "contributor" or must_change_password=True.

**Request bodies:**

| Endpoint | Field | Type | Required | Validation |
|----------|-------|------|----------|------------|
| POST (create) | title | string | Yes | 1–200 chars |
| POST (create) | body_json | string | Yes | Non-empty TipTap JSON string |
| PATCH (update) | title | string | No | 1–200 chars if provided |
| PATCH (update) | body_json | string | No | Non-empty TipTap JSON string if provided; at least one of title or body_json must be present |
| submit / withdraw | — | — | — | No request body |

**Status machine (enforced server-side only):**
- draft → submitted (via submit action)
- submitted → draft (via withdraw action)
- revisions_requested → submitted (via submit action, subject to cap check)
- All other transitions return 409 invalid_status_transition

**Response shapes:**

| Scenario | HTTP status | Response body |
|----------|-------------|---------------|
| Create success | 201 | `{id, title, status, author_id, created_at, updated_at}` |
| Update / submit / withdraw success | 200 | `{id, title, status, updated_at}` |
| List success | 200 | `[{id, title, status, updated_at, revision_notes?}]` sorted by updated_at desc |
| Get single success | 200 | Full article object; includes revision_notes if status="revisions_requested" |
| Submission cap | 409 | `{"code": "active_submission_exists"}` |
| Wrong owner | 403 | `{"code": "forbidden"}` |
| Invalid transition | 409 | `{"code": "invalid_status_transition", "current_status": "<value>"}` |

**Side effects:**
- Create: Article.author_id set to authenticated contributor's ID; Article.status set to "draft"; author_id is immutable after creation
- Submit: submission cap checked atomically with the status update inside a single DB transaction; status set to "submitted"
- Withdraw: status set to "draft"; no additional side effects
- All writes: updated_at refreshed on every mutating operation
- On submit and withdraw: structured log emitted with request_id, contributor_id, article_id, action, outcome, duration_ms

## Non-functional requirements
- **Performance:** All endpoints p95 < 300ms measured at the application layer. No LLM calls. Queries on author_id and status must be covered by database indexes.
- **Rate-limit behavior:** No per-endpoint rate limit beyond standard platform middleware. Submit and withdraw are non-idempotent — calling either a second time on an already-transitioned article returns 409 invalid_status_transition, not a repeated success.
- **Accessibility:** Not applicable — JSON API with no UI surface.
- **Error handling:** All 409 responses include a code field drawn from the set {active_submission_exists, invalid_status_transition}. 403 responses include code="forbidden". Where applicable, 409 bodies include current_status so the client can display a contextual message without a follow-up GET. 401 returned if token is absent or invalid; 403 if role or must_change_password check fails.
- **Offline / degraded:** If the database is unavailable, all endpoints return 503. Structured logging must still capture the failure with request_id and duration_ms.
- **Security / privacy:** All endpoints require a valid JWT; unauthenticated requests return 401 before any business logic executes. Every query filters by author_id = current_user.id — no cross-contributor data is returned or mutated under any code path. author_id is set at creation and never accepted from the request body. body_json validated as non-empty on submit (not on save, to permit autosave of partial drafts). Admin-only fields (tags, quarter, is_curated_pick) are not accepted or returned by these endpoints.

## Out of scope for this story
- Tags, quarter assignment, and is_curated_pick — admin-only fields not exposed here
- Publish action — admin-only, covered by US-011
- Image or file upload of any kind
- Applicant-facing email notifications on status change
- Pagination or filtering on the list endpoint (v1 returns all articles for the contributor)

## Dependencies
- **Stories:** US-012 (Role enforcement — require_contributor dependency) must be in place before any endpoint here can be wired up. US-008 (Draft authoring UI) and US-007 (Contributor dashboard) consume these endpoints but do not block this story's implementation.
- **Backend prereqs:** Article model extended with: author_id FK (nullable for existing admin-authored articles), revision_notes field (plain text, nullable), and status enum values "submitted" and "revisions_requested" added alongside existing values. Existing article_dao.py and article_service.py extended — not replaced.
- **Frontend prereqs:** _None._
- **Data / config:** No new env vars required. Database indexes on (author_id, status) and (author_id, updated_at) must be added in the migration accompanying this story.

## Open questions for architect
1. author_id FK on Article — should it be nullable (existing admin articles have no author) or backfilled with a super-admin user ID? Decision affects the migration strategy and whether list queries need a nullable guard.
2. revision_notes — added directly to the Article table or extracted into a separate ArticleRevision table for history? v1 only needs the latest note; architect to confirm the simpler path is acceptable and document the upgrade path.
3. require_contributor dependency — should this be a new named dependency in app/dependencies.py or a parameterised variant of the existing get_current_user? Architect to confirm the pattern before implementation so all contributor endpoints are consistent.
4. Submission cap atomic check — should the cap be enforced with SELECT … FOR UPDATE or an application-level advisory lock? Architect to confirm the pattern is consistent with existing DB transaction usage in article_service.py.

## Open questions for designer
_None. This is a backend story with no UI surface._

## Definition of Done
- [ ] All eight acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: p95 < 300ms confirmed under representative load; data-isolation guarantee tested by attempting cross-contributor access
- [ ] Backend tests: happy path for all six endpoints + all error paths (403 wrong owner, 403 wrong role, 409 cap, 409 invalid transition, 422 validation, 401 unauthenticated); `/pr-review-backend` passes
- [ ] Frontend tests: not applicable for this story
- [ ] OpenAPI schema updated to reflect all six endpoints and all response shapes; TypeScript types regenerated so US-007 and US-008 consumers can update their clients
- [ ] Submission cap atomic path exercised at least once in QA (two concurrent submit requests for the same contributor)
- [ ] Structured log output verified on submit and withdraw: request_id, contributor_id, article_id, action, outcome, duration_ms all present
- [ ] author_id immutability verified: PATCH request including author_id in body is rejected or silently ignored without altering the stored value
- [ ] Contributor can complete the full draft-to-submitted journey end-to-end on a fresh environment

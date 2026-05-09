---
id: US-010
epic: EPIC-002
title: Super-admin Submission Review Queue (UI)
domain: UI
status: draft
priority: P0
estimate: L
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-009, US-011]
tags: [superadmin, moderation, review-queue, approve, revisions]
---

# Super-admin Submission Review Queue (UI)

## Story
**As a** super-admin
**I want** to see all submitted contributor drafts and act on them
**So that** I can approve articles for publication or send them back with revision notes

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** The super-admin has landed on the admin area and navigates to the review queue — the editorial moderation surface where submitted contributor drafts accumulate. This is the single point of decision for the publication pipeline: every contributor-submitted article must pass through this queue before it can reach readers.
**Why now:** Without this screen the editorial moderation loop is incomplete. Contributor drafts pile up with no action path. This story is P0 because all upstream contributor work (US-008, US-009) produces output that has nowhere to go until the review queue exists.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Non-empty queue
- **Given** the super-admin is on the submission review queue page
- **When** submitted drafts exist
- **Then** each draft renders as a table row showing: contributor name, article title, submitted date, and an expand toggle
- **And** rows are sorted by submitted date ascending (oldest first)

### Scenario 2: Expand detail panel
- **Given** the super-admin clicks the expand toggle on a row
- **When** the panel opens
- **Then** the full article body is shown read-only
- **And** the contributor name is displayed in the panel
- **And** Approve and "Request Revisions" buttons are visible in the panel

### Scenario 3: Approve
- **Given** the super-admin clicks Approve in the detail panel
- **When** they confirm the confirmation dialog
- **Then** `POST /api/v1/admin/articles/{id}/approve` is called
- **And** the row is removed from the queue optimistically
- **And** a success toast shows "Article approved and published"

### Scenario 4: Request revisions
- **Given** the super-admin clicks "Request Revisions" in the detail panel
- **When** a plain-text notes field appears and they enter notes and submit
- **Then** `POST /api/v1/admin/articles/{id}/request-revisions` is called with the notes
- **And** the row is removed from the queue optimistically
- **And** a success toast shows "Revision request sent"

### Scenario 5: Request revisions with empty notes
- **Given** the super-admin clicks "Request Revisions" and submits without entering notes
- **When** client-side validation fires
- **Then** an inline error is shown: "Feedback notes are required"
- **And** the form is not submitted

### Scenario 6: Empty queue
- **Given** no submitted drafts exist
- **When** the super-admin visits the queue page
- **Then** an empty state is shown: "No articles awaiting review"

### Scenario 7: API failure on load
- **Given** the queue API call fails
- **When** the page loads
- **Then** an error message is shown with a "Retry" button
- **And** no partial data is displayed

### Scenario 8: Action failure
- **Given** an approve or request-revisions API call fails
- **When** the action is attempted
- **Then** the row is restored to the queue
- **And** an error toast shows "Action failed — please try again"

## Behavioral contract

**Inputs:**

| Input | Required | Validation |
|-------|----------|------------|
| Super-admin bearer token | Yes | 403 if missing or role is not super-admin |
| Query parameters | No | None in v1 |
| Request Revisions notes | Yes (when submitting revisions) | Plain text, 1–2000 chars, non-empty after trim |

**Outputs / observable changes:**

| State | UI output |
|-------|-----------|
| Loading | Skeleton rows |
| Loaded | Table: contributor name, article title, submitted date, expand toggle; sorted oldest-first |
| Row expanded | Read-only article body, contributor name, Approve + Request Revisions buttons |
| Request Revisions clicked | Plain-text notes field appears inline in panel; Submit + Cancel buttons |
| Approve confirmed | Row removed, toast "Article approved and published" |
| Revisions submitted | Row removed, toast "Revision request sent" |
| Empty | "No articles awaiting review" |
| API error on load | Error message + Retry button, no partial rows |
| Action failure | Row restored, error toast "Action failed — please try again" |

**Side effects:**

- Approve: optimistic row removal on confirmation; row restored on 4xx/5xx response
- Request revisions: optimistic row removal on submit; row restored on 4xx/5xx response
- Notes field: dismissed (not submitted) on Cancel; cleared on successful submission
- APIs consumed:
  - `GET /api/v1/admin/articles?status=submitted` — queue data source (US-011)
  - `POST /api/v1/admin/articles/{id}/approve` — approve action (US-011)
  - `POST /api/v1/admin/articles/{id}/request-revisions` — revision request with notes (US-011)

## Non-functional requirements

- **Performance:** Queue renders within 1s of page load on standard broadband.
- **Rate-limit behavior:** Not applicable to queue load (`GET`). If `POST /api/v1/admin/articles/{id}/approve` or `POST /api/v1/admin/articles/{id}/request-revisions` returns 429, treat as action failure: restore the row and show error toast "Action failed — please try again".
- **Accessibility:** WCAG 2.2 AA. Table has `role="table"` semantics. Expand toggle has `aria-expanded` reflecting open/closed state. Detail panel is announced via `aria-live="polite"` on open. Approve and "Request Revisions" buttons are reachable by keyboard. Confirmation dialog for Approve traps focus until dismissed and returns focus to the Approve button on close. Notes textarea has a visible label "Feedback notes" and `aria-required="true"`; inline validation error is linked to the textarea via `aria-describedby`. Read-only article body region has `aria-label` and `aria-readonly="true"`.
- **Error handling:** API failure on load renders an error message and a "Retry" button; no partial rows are shown. Action failure restores the row optimistically removed and shows error toast "Action failed — please try again". 403 response on page load redirects to the 403 page. Unauthenticated users are redirected to login.
- **Offline / degraded:** If the backend is unreachable on load, the API failure on load path applies (error + Retry, no partial state). If the backend is unreachable during an action, the action failure path applies (row restored + error toast).
- **Security / privacy:** Route renders only for super-admin role; any other authenticated role is redirected to a 403 page; unauthenticated requests are redirected to login. No client-side role filtering substitutes for server-side enforcement — the API returns 403 for non-super-admin tokens.
- **Optimistic UI:** Row is removed from the table immediately on action confirmation; restored with error toast if the API returns 4xx or 5xx.
- **Validation:** Notes field has client-side check for non-empty content before the API call is made.
- **Notes length:** Plain text, max 2000 characters; character count shown when within 200 characters of the limit.
- **Layout:** Slots into existing `AdminLayout.tsx` — no new layout shell required.

## Out of scope for this story
- Hard-reject action (v1)
- Pagination of the queue (v1)
- Bulk approve or bulk request-revisions actions
- Inline editing of article body by the admin

## Dependencies
- **Stories:** US-011 (Admin approve/request-revisions API) must ship first or be available as a contract-accurate stub — provides all three API endpoints consumed here. US-009 (Contributor article CRUD) must ship first — the `revision_notes` field on the article object is consumed in the detail panel.
- **Backend prereqs:** `GET /api/v1/admin/articles?status=submitted`, `POST /api/v1/admin/articles/{id}/approve`, and `POST /api/v1/admin/articles/{id}/request-revisions` — all defined in US-011. Super-admin auth guard matching `SUPER_ADMIN_EMAIL` enforced at the route level.
- **Frontend prereqs:** Existing `AdminLayout.tsx` — queue page slots into the admin shell without a new layout wrapper.
- **Data / config:** _None._

## Open questions for architect
_None._

## Open questions for designer
1. Article body in detail panel — rendered as formatted HTML (from TipTap JSON) or plain text preview?
2. Request Revisions notes field — appears inline below the Approve/Request Revisions buttons in the expanded panel, or replaces those buttons entirely when triggered?
3. Submitted date column — absolute date, relative ("3 days ago"), or both (relative with absolute on hover)?

## Definition of Done
- [ ] All eight acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: queue renders within 1s, all a11y requirements confirmed via automated check and manual keyboard navigation
- [ ] Table `role="table"` semantics and expand toggle `aria-expanded` state verified
- [ ] Detail panel `aria-live="polite"` announcement confirmed with a screen reader
- [ ] Approve confirmation dialog verified for focus trap and focus return to Approve button on close
- [ ] Notes textarea verified: visible label "Feedback notes", `aria-required="true"`, inline error linked via `aria-describedby`
- [ ] Read-only article body region verified with `aria-label` and `aria-readonly="true"`
- [ ] Optimistic row removal on Approve confirmed; row restored with error toast on API failure
- [ ] Optimistic row removal on Request Revisions confirmed; row restored with error toast on API failure
- [ ] Notes field: Cancel dismisses without submission; cleared on successful submission
- [ ] Character count appears when within 200 characters of 2000-char limit
- [ ] Client-side empty-notes validation fires before API call; inline error "Feedback notes are required" shown
- [ ] Empty state "No articles awaiting review" rendered when queue is empty
- [ ] API failure on load shows error + Retry; no partial rows visible
- [ ] Route guard verified: unauthenticated → login, non-super-admin → 403
- [ ] Frontend tests: all eight scenarios covered; optimistic UI, error paths, and validation each tested
- [ ] OpenAPI types regenerated if the articles API contract changed
- [ ] Super-admin can load the queue, expand a draft, approve it, and request revisions end-to-end on a fresh environment

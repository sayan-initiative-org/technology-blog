---
id: US-003
epic: contributor-onboarding-moderation
title: Super-admin signup queue (UI)
domain: UI
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-004]
tags: [admin, contributor, onboarding, moderation, queue]
---

# Super-admin signup queue (UI)

## Story
**As a** super-admin
**I want** to see all pending contributor applications with their details
**So that** I can make informed approve/reject decisions without leaving the admin dashboard

## Context
**Epic:** [contributor-onboarding-moderation](../EPIC.md)
**Journey point:** Post-application receipt — the super-admin enters the queue page to review, expand, and act on pending contributor applications submitted via the public signup form (US-001).
**Why now:** Without this view, the super-admin has no in-product way to action pending applications; moderation is the core gatekeeping step that unblocks contributor account provisioning (US-004/US-005) and makes the onboarding funnel end-to-end functional.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Non-empty queue
- **Given** the super-admin is on the signup queue page
- **When** pending applications exist
- **Then** each application renders as a table row showing applicant name, email, applied date, and an expand toggle
- **And** rows are sorted newest-first

### Scenario 2: Expand detail panel
- **Given** the super-admin clicks the expand toggle on a row
- **When** the panel opens
- **Then** bio, reason, links (each clickable), and sample URL (clickable) are shown inline below the row
- **And** Approve and Reject buttons are visible in the panel

### Scenario 3: Approve
- **Given** the super-admin clicks Approve in the detail panel
- **When** they confirm the confirmation dialog
- **Then** the row is removed from the table
- **And** a success toast shows "Application approved — account created"
- **And** the contributor account is provisioned via US-004/US-005

### Scenario 4: Reject
- **Given** the super-admin clicks Reject in the detail panel
- **When** they confirm the confirmation dialog
- **Then** the row is removed from the table
- **And** a success toast shows "Application rejected"
- **And** the 60-day cooldown is set server-side

### Scenario 5: Empty queue
- **Given** no pending applications exist
- **When** the super-admin visits the queue page
- **Then** an empty state message is shown: "No pending applications"

### Scenario 6: API failure on load
- **Given** the queue API call fails (network error or 5xx)
- **When** the page loads
- **Then** an error message is shown with a "Retry" button
- **And** no partial data is displayed

## Behavioral contract

**Inputs:**
- Super-admin bearer token (required — 403 returned if missing or bearer token belongs to a non-super-admin role)
- No query parameters in v1 (no pagination, no search)

**Outputs / observable changes:**

| State | UI output |
|-------|-----------|
| Loading | Skeleton rows in table |
| Loaded | Table with columns: Name, Email, Applied date, Expand toggle |
| Row expanded | Detail panel: bio, reason, links (anchor tags), sample URL (anchor tag), Approve + Reject buttons |
| Approve confirmed | Row removed, success toast "Application approved — account created" |
| Reject confirmed | Row removed, success toast "Application rejected" |
| Empty | "No pending applications" empty state |
| API error | Error message + Retry button, no partial rows |

**Side effects:**
- Approve triggers POST /api/v1/admin/contributor-applications/{id}/approve (US-004)
- Reject triggers POST /api/v1/admin/contributor-applications/{id}/reject (US-004)
- Both actions optimistically remove the row immediately; the row is restored on API error

## Non-functional requirements
- **Performance:** Queue list renders within 1s of page load on standard broadband.
- **Rate-limit behavior:** No OpenRouter calls in this story. API action failures (4xx/5xx) are handled as described in the error handling requirement below.
- **Accessibility:** WCAG 2.2 AA. Table carries correct `role="table"` semantics. The expand toggle carries `aria-expanded` state reflecting open/closed. The detail panel is announced via `aria-live="polite"` when it opens. Approve and Reject buttons are reachable by keyboard. The confirmation dialog traps focus until dismissed. External links (applicant-provided links and sample URL) open in a new tab and carry an `aria-label` indicating they open externally.
- **Error handling:** API failure on page load shows an error message and a "Retry" button with no partial rows rendered. API failure on an approve or reject action restores the optimistically removed row and shows an error toast "Action failed — please try again".
- **Offline / degraded:** Backend unreachable on load falls into the API failure on load path above (error + Retry). No offline queueing required.
- **Security / privacy:** Route is accessible only to the super-admin role. Any other authenticated role is redirected to a 403 page. Unauthenticated visitors are redirected to the login page. Applicant PII (name, email, bio) is displayed only within this protected route and is not cached client-side beyond the current session.

## Out of scope for this story
- Pagination (v1 — full list returned in a single response)
- Search or filter controls
- Bulk approve/reject actions
- Application detail rendered on a separate page/route

## Dependencies
- **Stories:** US-004 (Signup approve/reject API) — Approve and Reject buttons call those endpoints; US-004 must be implemented or mocked with a contract-accurate stub before this story can be tested end-to-end.
- **Backend prereqs:** GET /api/v1/admin/contributor-applications?status=pending (queue data source); POST /api/v1/admin/contributor-applications/{id}/approve; POST /api/v1/admin/contributor-applications/{id}/reject.
- **Frontend prereqs:** Super-admin auth guard at route level matching SUPER_ADMIN_EMAIL; existing AdminLayout.tsx — the queue page slots into the admin shell.
- **Data / config:** _None._

## Open questions for architect
_None._

## Open questions for designer
1. Confirmation dialog copy — Approve: "Approve this applicant and create their account?" Reject: "Reject this application? They may reapply in 60 days." — confirm or revise?
2. Detail panel — slides down inline below the row, or overlays as a drawer/sheet?
3. Error toast vs inline error for failed actions — should the pattern match existing admin toast conventions?

## Definition of Done
- [ ] All acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: queue renders within 1s on standard broadband, all a11y requirements confirmed via automated check and manual keyboard navigation, focus trap in confirmation dialog verified
- [ ] Backend tests: happy path + error paths for approve and reject; `/pr-review-backend` passes
- [ ] Frontend tests: all six scenarios covered; optimistic removal and row-restore behaviour verified; `/pr-review-frontend` passes
- [ ] OpenAPI types regenerated if the contributor-applications API contract changed
- [ ] Approval and rejection paths each exercised at least once in QA, including the API-failure/row-restore path
- [ ] External links verified to open in new tab with correct aria-label
- [ ] Super-admin can complete the full approve and reject journey end-to-end on a fresh environment with a seeded pending application

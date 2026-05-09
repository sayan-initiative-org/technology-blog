---
id: US-001
epic: contributor-onboarding-moderation
title: Contributor Signup Form
domain: UI
status: draft
priority: P0
estimate: M
created: 2026-05-08
updated: 2026-05-08
depends_on: [US-002]
tags: [contributor, onboarding, signup, public-form]
---

# Contributor Signup Form

## Story
**As a** aspiring contributor
**I want** to fill a public signup form
**So that** I can apply to write for the publication without needing an account

## Context
**Epic:** [contributor-onboarding-moderation](../EPIC.md)
**Journey point:** First touchpoint — an aspiring contributor discovers the publication and initiates the application process before any account or relationship exists.
**Why now:** No pathway currently exists for contributors to self-apply; all onboarding is manual and gated behind direct contact. This story opens the top of the funnel and unblocks all downstream moderation work.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Happy path — valid submission
- **Given** an unauthenticated visitor is on the public signup page
- **When** they submit the form with valid name, email, bio, and reason (and optionally links and/or sample URL)
- **Then** the form shows a success state with the message "Application received — we'll be in touch"
- **And** all form fields are cleared
- **And** no user account is created

### Scenario 2: Validation error — required field empty or invalid email
- **Given** an unauthenticated visitor is on the public signup page
- **When** they submit the form with a required field left empty or an email that does not match RFC 5322 format
- **Then** each invalid field shows an inline error message linked to that field via `aria-describedby`
- **And** the form is not submitted to the API
- **And** focus moves to the first invalid field

### Scenario 3: Rate limit — 6th submission within the hour
- **Given** the same IP address has already submitted the form 5 times within the last hour
- **When** they attempt a 6th submission
- **Then** the API returns 429
- **And** the UI shows "Too many applications from this device — please try again later"
- **And** the submit button is disabled for the remainder of the current hour-long window

### Scenario 4: Cooldown active — previously rejected email
- **Given** the submitted email address was associated with a rejected application within the last 60 days
- **When** the form is submitted
- **Then** the API returns 409
- **And** the UI shows "An application for this email was recently reviewed — you may reapply after [date]"

### Scenario 5: Duplicate pending — unreviewed application already exists
- **Given** the submitted email address already has a pending (unreviewed) application on record
- **When** the form is submitted
- **Then** the API returns 409
- **And** the UI shows "An application for this email is already under review"

## Behavioral contract

**Inputs:**

| Field | Required | Validation |
|-------|----------|------------|
| name | Yes | 2–100 chars, non-empty after trim |
| email | Yes | Valid RFC 5322 format, max 254 chars |
| bio | Yes | 50–500 chars |
| reason | Yes | 50–1000 chars |
| links | No | Up to 3 URLs; each must be a valid https:// URL, max 2048 chars each |
| sample_url | No | Single valid https:// URL, max 2048 chars |

**Outputs / observable changes:**

- HTTP 200 — success state is rendered in place of (or replacing) the form; all fields are cleared
- HTTP 409 — a contextual error message is displayed distinguishing the cooldown case (includes reapply date) from the duplicate-pending case
- HTTP 422 — per-field inline validation error messages appear adjacent to each offending field
- HTTP 429 — a rate-limit message is shown and the submit button is disabled for the remainder of the hour

**Side effects:**

- On success: an application record is persisted server-side with status "pending"
- No user account is created at any point
- No confirmation email is sent to the applicant on submission; acknowledgement is UI-only
- Validation errors, rate-limit responses, and network failures produce no persistent side effects

## Non-functional requirements

- **Performance:** Form renders and is interactive in under 1 second on a simulated 3G connection (Chrome DevTools "Slow 3G" profile).
- **Rate-limit behavior:** The server enforces a maximum of 5 submissions per IP per hour and returns 429 on breach. The UI reflects the 429 with a user-readable message and disables the submit button for the remainder of the current window. No client-side countdown is required in v1.
- **Accessibility:** WCAG 2.2 AA. All inputs have visible, associated `<label>` elements. Inline error messages are linked to their input via `aria-describedby`. On submit failure, focus moves programmatically to the first invalid field. The submit button carries an accessible name at all times. Loading state during API call is announced via an `aria-live="polite"` region.
- **Error handling:** A network failure during submission (no response or connection error) shows "Something went wrong — please try again" without clearing form data, so the user does not lose their input.
- **Responsive:** The form must be usable on viewports 320px wide and above.
- **Validation:** Client-side validation mirrors server-side rules for empty-field and email-format checks; these errors must not require an API round-trip. URL format and character-count checks may be validated client-side as well.
- **Security / privacy:** The form endpoint (`POST /api/v1/contributor-signup`) is public. Unauthenticated writes are the only permitted action. No auth token or session is created or expected. No PII beyond the submitted fields is collected or logged.
- **Offline / degraded:** If the backend is unreachable, the network-failure error path (above) applies. No offline queueing is required.

## Out of scope for this story
- Super-admin notification triggered on new application receipt (covered by US-002)
- Any authentication, session creation, or account provisioning
- Applicant-facing confirmation email on submission
- Admin review UI or status updates visible to the applicant

## Dependencies
- **Stories:** US-002 (Signup Application API) must be implemented first or mocked with a contract-accurate stub before this story can be tested end-to-end.
- **Backend prereqs:** `POST /api/v1/contributor-signup` endpoint returning 200 / 409 / 422 / 429 with documented response bodies.
- **Frontend prereqs:** _None._
- **Data / config:** _None._

## Open questions for architect
_None._

## Open questions for designer
1. Visual treatment of required vs optional fields — should optional fields carry a label suffix "(optional)" or be grouped in a separate section?
2. Success state — should the success message replace the form inline, or should the user be navigated to a separate confirmation page?
3. Cooldown 409 — should the UI expose the exact reapply date or a relative duration (e.g. "in approximately 45 days")?

## Definition of Done
- [ ] All acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: form interactive under 1s on simulated 3G, all a11y requirements confirmed via automated check and manual keyboard navigation
- [ ] Backend tests: happy path + all error paths (409 cooldown, 409 duplicate, 422, 429)
- [ ] Frontend tests: all five scenarios covered; component behaviour verified for focus management and aria-describedby linkage
- [ ] OpenAPI types regenerated if the contributor-signup API contract changed
- [ ] Rate-limit path (429) exercised at least once in QA
- [ ] Network-failure path exercised at least once in QA with form-data preservation confirmed
- [ ] Persona (unauthenticated visitor) can complete the full application journey end-to-end on a fresh environment with no existing session

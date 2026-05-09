---
id: US-006a
epic: contributor-onboarding-moderation
title: First-Login Forced Password Change (UI)
domain: UI
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-005, US-006b]
tags: [contributor, onboarding, password, security, route-guard]
---

# First-Login Forced Password Change (UI)

## Story
**As a** newly provisioned contributor
**I want** to be prompted to set my own password on first login
**So that** my account is secured and the temp password is no longer valid

## Context
**Epic:** [contributor-onboarding-moderation](../EPIC.md)
**Journey point:** Immediately after first login — the contributor has authenticated with their temporary password and is intercepted before they can access any contributor feature.
**Why now:** Without this gate, contributors operate indefinitely on a temporary password they did not choose, which is a security liability and a trust gap. This story closes that gap before any contributor work is exposed.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Redirected post-login
- **Given** a contributor logs in with their temporary password and `must_change_password=True`
- **When** login succeeds
- **Then** they are redirected to `/contributor/change-password`
- **And** all other contributor routes remain blocked until the password has been changed

### Scenario 2: Password changed successfully
- **Given** the contributor is on the `/contributor/change-password` screen
- **When** they submit a valid new password that meets strength requirements and both fields match
- **Then** `POST /api/v1/contributor/change-password` is called
- **And** `must_change_password` is cleared server-side
- **And** the contributor is redirected to the contributor dashboard

### Scenario 3: Passwords don't match
- **Given** the contributor is on the `/contributor/change-password` screen
- **When** they submit with mismatched `new_password` and `confirm_password` fields
- **Then** an inline error appears on the confirm field: "Passwords do not match"
- **And** the form is not submitted to the API
- **And** focus moves to the confirm password field

### Scenario 4: Password too weak
- **Given** the contributor submits a password that fails strength rules
- **When** client-side validation fires or the API returns 422
- **Then** an inline error appears on the new password field with a specific failure reason (e.g. "Must be at least 8 characters")
- **And** the form is not submitted (or the failed submission is surfaced without clearing fields)

### Scenario 5: Expired temporary password
- **Given** the contributor attempts login after `temp_password_expires_at` has passed
- **When** the login API returns `401 temp_password_expired`
- **Then** the login page shows: "Your temporary password has expired — please contact the administrator"

### Scenario 6: Attempts to skip
- **Given** the contributor is authenticated with `must_change_password=True`
- **When** they navigate to any contributor route other than `/contributor/change-password`
- **Then** they are redirected back to `/contributor/change-password`

## Behavioral contract

**Inputs:**

| Field | Required | Validation |
|-------|----------|------------|
| new_password | Yes | ≥8 chars, ≥1 uppercase, ≥1 digit, ≥1 special character |
| confirm_password | Yes | Must match `new_password` exactly |

**Outputs / observable changes:**

| State | UI output |
|-------|-----------|
| Redirected post-login | `/contributor/change-password` screen rendered |
| Passwords mismatch | Inline error on confirm field; focus moves to confirm field |
| Weak password | Inline error on new_password field with specific failure reason |
| Success | Redirect to `/contributor/dashboard` |
| Expired temp password | Login page error: "Your temporary password has expired — please contact the administrator" |
| Skip attempt | Redirect back to `/contributor/change-password` |

**Side effects:**

- On success: `POST /api/v1/contributor/change-password` called; `must_change_password` set to `False` and `temp_password_expires_at` cleared server-side (owned by US-006b)
- A new JWT with updated claims is issued server-side (US-006b); the client stores the new JWT and discards the old one immediately
- Route guard checks `must_change_password` from JWT claims or `/me` response on every contributor route transition — not only on initial login

## Non-functional requirements

- **Performance:** The `/contributor/change-password` screen renders and is interactive in under 1 second on standard broadband.
- **Rate-limit behavior:** If `POST /api/v1/contributor/change-password` returns 429, the UI shows "Too many attempts — please wait before trying again" and disables the submit button. No client-side countdown required in v1.
- **Accessibility:** WCAG 2.2 AA. Both password fields have visible `<label>` elements. Inline errors are linked to their respective fields via `aria-describedby`. On a failed submit, focus moves programmatically to the first error field. The password visibility toggle carries an accessible name and reflects its state via `aria-pressed`. The success redirect is announced via an `aria-live="polite"` region before navigation occurs.
- **Error handling:** API failure on submit (non-422, non-401 error) shows "Something went wrong — please try again"; both password fields are cleared for security. Expired-temp-password 401 is distinguished from a generic auth failure and renders its own message on the login page.
- **Offline / degraded:** If the backend is unreachable when the contributor submits, the generic "Something went wrong — please try again" error path applies. Both password fields are cleared. No offline queueing is required.
- **Security / privacy:** The new password is never logged or echoed in any API response. Client-side strength validation mirrors server-side rules so that obvious failures (e.g. too short, missing required character class) do not require an API round-trip. The old JWT is discarded client-side immediately on a successful password change; the new JWT is stored in its place.

## Out of scope for this story
- Password reset flow for forgotten passwords (separate epic)
- Email confirmation of password change
- Enforcing the password change gate on non-contributor roles (admin, superadmin)

## Dependencies
- **Stories:** US-005 (contributor account provisioning) sets `must_change_password=True` — this story reads that flag. US-006b (change-password API) must be implemented first or mocked with a contract-accurate stub before this story can be tested end-to-end.
- **Backend prereqs:** `POST /api/v1/contributor/change-password` returning 200 / 422 / 401; existing login endpoint (`/auth/login`) must pass `must_change_password` state to the client post-login.
- **Frontend prereqs:** Route guard mechanism for contributor routes capable of reading `must_change_password` from JWT claims or `/me` response.
- **Data / config:** _None._

## Open questions for architect
1. Is `must_change_password` encoded in JWT claims, or does the client call `/me` after login to determine the redirect target?
2. Is a new JWT issued after a successful password change, or does the existing token remain valid with updated state?

## Open questions for designer
1. Screen tone and copy — is the "Set your password to get started" welcome framing confirmed, as opposed to a security-warning tone?
2. Should the screen display the contributor's name as a personalised welcome?
3. Password strength indicator — should the screen show a visual strength meter or a text rules list only?

## Definition of Done
- [ ] All six acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: screen interactive under 1s, all a11y requirements confirmed via automated check and manual keyboard navigation
- [ ] Both password fields and the visibility toggle verified for correct `aria-describedby`, `aria-pressed`, and focus management
- [ ] `aria-live` announcement fires before success navigation
- [ ] Backend tests: happy path + all error paths (422 weak password, 401 expired, 429); handled by US-006b
- [ ] Frontend tests: all six scenarios covered; route-guard redirect behaviour verified for every guarded contributor route
- [ ] Old JWT discarded and new JWT stored immediately on success — verified in QA
- [ ] API failure path exercised in QA with confirmation that both password fields are cleared
- [ ] OpenAPI types regenerated if the change-password API contract changed
- [ ] Contributor can complete the forced password change and land on the dashboard end-to-end on a fresh environment

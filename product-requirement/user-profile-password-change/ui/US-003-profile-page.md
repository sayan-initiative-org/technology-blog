---
id: US-003
epic: EPIC-user-profile-password-change
title: Profile & password-change page (admin/super_admin roles)
domain: UI
status: draft
priority: P0
estimate: M
created: 2026-05-23
updated: 2026-05-23
depends_on: [US-001, US-002]
tags: [profile, password-change, admin, super_admin, settings, auth]
---

# Profile & Password-Change Page (admin/super_admin roles)

## Story
**As an** admin or super_admin user
**I want** a profile settings page that shows my username and email and lets me change my password
**So that** I can manage my account credentials without contacting an admin

## Context
**Epic:** [user-profile-password-change](../backend/US-001-update-password-api.md)
**Journey point:** After authentication — the admin/super_admin user is logged in and navigates to /profile to view their identity details or rotate their password.
**Why now:** Admins and super_admins have no self-service credential management path today. Any password change requires out-of-band admin intervention, which creates operational friction and a security gap if credentials are compromised. This story delivers the minimum viable self-service surface for those roles.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Profile card loads
- **Given** the user is authenticated as admin or super_admin
- **And** they navigate to /profile
- **When** the page mounts
- **Then** the user's name and email are displayed, sourced from the GET /auth/me response
- **And** both name and email are rendered as read-only text (no input elements for those fields)
- **And** the page title is visible and reachable via keyboard focus

### Scenario 2: Successful password change
- **Given** the user is on /profile
- **And** current_password is correct
- **And** new_password satisfies all four password rules
- **And** the confirm value matches new_password exactly
- **When** the user submits the form
- **Then** POST /auth/update-password is called with {current_password, new_password}
- **And** the fresh JWT and user object are stored in AuthContext via setSession()
- **And** a success toast appears with the message "Password updated successfully"
- **And** all three form fields are cleared

### Scenario 3: Wrong current password
- **Given** the user submits the password-change form
- **And** the current_password value is incorrect
- **When** the API responds with 400 {code: "wrong_password"}
- **Then** an inline error is rendered below the form: "Current password is incorrect"
- **And** all three form fields remain populated (no data loss)
- **And** focus moves programmatically to the current-password field

### Scenario 4: Weak new password (real-time feedback)
- **Given** the user is typing in the new-password field
- **When** the value fails any of the four password rules
- **Then** failing rule items are rendered in muted colour with a "○" marker
- **And** passing rule items are rendered in green with a "✓" marker
- **And** the submit button is disabled until all four rules pass
- **And** the strength checklist updates on every keystroke without debounce

### Scenario 5: Confirm mismatch (pre-submit)
- **Given** the user has filled all three fields
- **And** the confirm value does not match new_password
- **When** the user clicks submit
- **Then** an inline error is rendered: "Passwords do not match"
- **And** no API call is made
- **And** focus moves programmatically to the confirm-password field

### Scenario 6: Network failure or 5xx
- **Given** the user submits a valid form
- **And** POST /auth/update-password returns a network error or 5xx response
- **When** the request fails
- **Then** an inline error is rendered: "Something went wrong. Please try again."
- **And** all three form fields remain populated
- **And** the submit button is re-enabled
- **And** no toast is shown

## Behavioral contract

**Inputs:**

| Field | Type | Notes |
|-------|------|-------|
| current_password | string | type="password"; required; non-empty to enable submit |
| new_password | string | type="password"; must satisfy all four rules |
| confirm | string | type="password"; must match new_password exactly |

**Outputs / observable changes:**

| Outcome | UI change |
|---------|-----------|
| Page mount | name and email displayed read-only from GET /auth/me |
| 200 on submit | setSession(token, user, false) called; success toast shown; form fields cleared |
| 400 wrong_password | Inline error below form: "Current password is incorrect"; focus → current-password field |
| 400/422 rule failure | Inline error listing failed rules; form fields remain populated |
| Confirm mismatch (client) | Inline error: "Passwords do not match"; focus → confirm-password field; no API call |
| 5xx / network error | Inline error: "Something went wrong. Please try again."; fields remain; submit re-enabled; no toast |
| 401 on any request | clearSession() called; redirect to /login |

**Side effects:**
- 1 GET /auth/me call on mount (skipped if AuthContext already holds a valid user object)
- 1 POST /auth/update-password call per submit
- On 200: setSession() from useAuth updates AuthContext — no direct localStorage writes in the component
- No page reload on any outcome

**Component state:**

| State variable | Type | Purpose |
|----------------|------|---------|
| currentPassword | string | Controlled value for current-password field |
| newPassword | string | Controlled value for new-password field; drives rule evaluation |
| confirm | string | Controlled value for confirm field |
| error | string \| null | Inline error message; null when no error |
| isPending | boolean | True while POST mutation is in flight |

**Submit disabled when:** isPending is true OR any password rule fails OR confirm ≠ newPassword OR currentPassword is empty.

**Auth guard:** Route /profile redirects to /login before render if no valid JWT is present.

## Non-functional requirements
- **Performance:** Profile card (name + email) is visible ≤ 200ms after route mount. Data sourced from GET /auth/me; if AuthContext already holds the user object, no network request is made and display is immediate.
- **Feedback timing:** Inline client-side validation errors (mismatch, rule failures) rendered ≤ 100ms after the submit click. API-sourced errors rendered as soon as the response arrives — no artificial delay.
- **Rate-limit behavior:** If POST /auth/update-password returns 429, the UI renders inline error: "Too many attempts — please wait before trying again." Submit button is disabled. No client-side countdown required in v1.
- **Accessibility:** WCAG 2.2 AA. All three password inputs have visible `<label>` elements with matching `htmlFor`. Inline error messages use `role="alert"` so screen readers announce them without focus. The password-strength checklist carries `aria-label="Password requirements"`. On validation failure, focus is managed programmatically to the offending field (current-password for wrong_password; confirm for mismatch). Color alone does not convey strength state — "✓" / "○" text markers accompany color coding (satisfies WCAG 1.4.1 non-text contrast).
- **Keyboard navigation:** Full tab order: name display → email display → current-password → new-password → confirm → submit button. No focus traps on any error or loading state.
- **Responsive:** Form max-width 448px, centered. Layout usable at 320px through 1440px viewport widths with no horizontal scroll.
- **Token storage:** On success, setSession() from useAuth is the only write path. The component must not write directly to localStorage or sessionStorage.
- **No flash of unauthenticated content:** Auth guard evaluates the JWT before any render; if no valid token is present, redirect to /login happens before paint.
- **Security / privacy:** Passwords are never logged or echoed in API responses. Client-side rule validation mirrors backend rules in schemas/auth.py so obvious failures do not require a round-trip.

**Password rules (must match backend schemas/auth.py):**
1. At least 8 characters
2. At least one uppercase letter
3. At least one digit
4. At least one special character: `!@#$%^&*()_+-=[]{};':"\\|,.<>/?`

## Out of scope for this story
- Editing name or email (read-only display only)
- Avatar or profile photo upload
- Role display or role switching
- Admin-specific profile fields beyond name and email
- Reader (role=user) access — separate epic

## Dependencies
- **Stories:** US-001 (POST /auth/update-password endpoint) must be implemented and reachable. US-002 (session invalidation / token-version claim) must return a fresh JWT on success so setSession() stores a valid token.
- **Backend prereqs:** GET /auth/me (backend/app/api/v1/auth.py line 99) — existing, must return {name, email}. POST /auth/update-password returning 200 with fresh JWT, 400 {code: "wrong_password"}, 401, 422 with rule details, and 5xx.
- **Frontend prereqs:** useAuth hook exposing setSession(), clearSession(), user, and token (frontend/src/hooks/useAuth.tsx). Reuse the RULES array and strength checklist component from ContributorSettingsPage (frontend/src/routes/contributor/ContributorSettingsPage.tsx line 10).
- **Data / config:** No new env vars or feature flags. Sonner toast library already installed.
- **Downstream:** US-004 (SiteHeader user-menu entry point) must link to /profile; this story owns the page, US-004 owns the nav entry.

## Open questions for architect
_None._ This story consumes existing endpoints (GET /auth/me, POST /auth/update-password) and produces no new infrastructure.

## Open questions for designer
1. Profile card layout — stacked (name above email) or inline label/value pairs?
2. Strength checklist placement — below new-password field (matching the existing ContributorSettingsPage pattern) or in a tooltip/popover?
3. Confirm entry point URL — /profile or /settings?

## Definition of Done
- [ ] All six acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: profile card visible ≤ 200ms; inline errors ≤ 100ms; a11y requirements confirmed via automated check and manual keyboard navigation
- [ ] All three password fields have correct visible labels, role="alert" on error containers, aria-label on strength checklist, and programmatic focus management — verified manually and with axe or equivalent
- [ ] Color + text marker (✓/○) combination confirmed — color alone does not carry state information
- [ ] Full tab order verified: name → email → current-password → new-password → confirm → submit
- [ ] Auth guard verified: unauthenticated visit to /profile redirects to /login before paint
- [ ] Backend tests: happy path + wrong_password + 422 + 5xx + 401 paths (owned by US-001 / US-002)
- [ ] Frontend tests: all six scenarios covered; setSession() call verified on success; no direct localStorage write confirmed
- [ ] Rate-limit (429) path exercised at least once in QA
- [ ] OpenAPI → TypeScript types regenerated if API contract changed
- [ ] Admin or super_admin user can view profile and change password end-to-end on a fresh environment

---
id: US-007
epic: contributor-onboarding-moderation
title: Contributor Dashboard (UI)
domain: UI
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-006a, US-008, US-009]
tags: [contributor, dashboard, drafts, editorial-feedback, route-guard]
---

# Contributor Dashboard (UI)

## Story
**As a** contributor
**I want** a dashboard showing only my own drafts, submissions, published articles, and revision notes
**So that** I can track my work and act on editorial feedback

## Context
**Epic:** [contributor-onboarding-moderation](../EPIC.md)
**Journey point:** The contributor has completed forced password change (US-006a) and lands on the dashboard — the primary home screen for all contributor activity. From here they initiate new articles, resume drafts, and respond to editorial feedback.
**Why now:** Without a dedicated dashboard, contributors have no single surface to track in-flight work or consume revision notes, making editorial feedback invisible and blocking the content pipeline. This story is P0 because no other contributor UI feature is useful without a home to navigate from.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Drafts exist
- **Given** an authenticated contributor with `must_change_password=False` is on the dashboard
- **When** they have at least one draft
- **Then** each draft renders as a row showing title, a status badge (one of: Draft / Submitted / Revisions Requested / Published), and last updated date
- **And** rows are sorted by `updated_at` descending

### Scenario 2: Revision notes visible
- **Given** a draft has `status="revisions_requested"`
- **When** the contributor views the dashboard
- **Then** the row shows an expandable "View feedback" toggle
- **And** expanding the toggle reveals the admin's plain-text revision notes inline below the row

### Scenario 3: Empty state
- **Given** the contributor has no drafts
- **When** the dashboard loads
- **Then** an empty state is shown with the copy "You haven't written anything yet" and a "Write your first article" CTA button

### Scenario 4: New draft navigation
- **Given** the contributor clicks "New article" or the empty-state "Write your first article" CTA
- **When** the click is registered
- **Then** they are navigated to `/contributor/editor/new`

### Scenario 5: Edit draft navigation
- **Given** a draft has `status="draft"` or `status="revisions_requested"`
- **When** the contributor clicks the row or an "Edit" action button
- **Then** they are navigated to `/contributor/editor/{id}`

### Scenario 6: Withdraw submission
- **Given** a draft has `status="submitted"`
- **When** the contributor clicks "Withdraw" and confirms the confirmation dialog
- **Then** `POST /api/v1/contributor/articles/{id}/withdraw` is called
- **And** the status badge updates immediately to "Draft" (optimistic)
- **And** a toast notification shows "Submission withdrawn"

### Scenario 7: API failure on load
- **Given** the dashboard API call to `GET /api/v1/contributor/articles` fails
- **When** the page loads
- **Then** an error message is displayed with a "Retry" button
- **And** no partial row data is displayed

## Behavioral contract

**Inputs:**

| Input | Detail |
|-------|--------|
| Contributor bearer token | Required. 401 if missing → redirect to login. 403 if wrong role. Redirect to `/contributor/change-password` if `must_change_password=True`. |
| Query parameters | None in v1 |

**Outputs / observable changes:**

| State | UI output |
|-------|-----------|
| Loading | Skeleton rows shown while awaiting API response |
| Loaded | List of draft rows: title, status badge, last updated date, contextual actions |
| `status="revisions_requested"` | Row has "View feedback" toggle; expanded panel shows plain-text revision notes |
| `status="submitted"` | Row has "Withdraw" action button |
| `status="draft"` | Row has "Edit" action button; row itself is also clickable |
| `status="published"` | Row has "View" action link pointing to the public article URL |
| Empty (no drafts) | Empty state with "You haven't written anything yet" and "Write your first article" CTA |
| API error on load | Error message with "Retry" button; no partial rows rendered |

**Side effects:**

- Withdraw: optimistic status badge update to "Draft" applied immediately; badge restored to "Submitted" and error toast "Withdrawal failed — please try again" shown on API failure
- No side effects on initial page load
- APIs consumed:
  - `GET /api/v1/contributor/articles` — returns only the authenticated contributor's own articles
  - `POST /api/v1/contributor/articles/{id}/withdraw` — withdraw a submitted draft (owned by US-009)

## Non-functional requirements

- **Performance:** Dashboard renders within 1 second of page load on standard broadband. Skeleton rows appear immediately so the layout does not shift when data arrives.
- **Rate-limit behavior:** Not applicable to dashboard load (GET). If `POST /api/v1/contributor/articles/{id}/withdraw` returns 429, the optimistic update is rolled back, the "Withdraw" button is re-enabled, and an error toast reads "Too many requests — please wait before trying again". No client-side countdown required in v1.
- **Accessibility:** WCAG 2.2 AA. Status badges convey state via text label, not colour alone. The "View feedback" toggle has a correct `aria-expanded` attribute reflecting open/closed state; the expanded notes region is announced via `aria-live="polite"`. The "Withdraw" confirmation dialog traps focus until dismissed and returns focus to the triggering button on close. "View" links for published articles carry a descriptive `aria-label` in the form "View published article: {title}". Skeleton rows include `aria-busy="true"` on the list container while loading.
- **Error handling:** API failure on load renders the error message and "Retry" button with no partial row data shown. API failure on withdraw rolls back the optimistic badge update and shows the error toast "Withdrawal failed — please try again"; the "Withdraw" button is re-enabled. Rate-limit (429) on withdraw uses its own distinct toast copy (see Rate-limit behavior above).
- **Offline / degraded:** If the backend is unreachable when the dashboard loads, the error + Retry path applies — same as any other load failure. No offline caching or queueing required in v1.
- **Security / privacy:** Route accessible only to role `contributor` with `must_change_password=False`. Redirect to `/contributor/change-password` if the flag is `True`. Redirect to login if unauthenticated. Return 403 for any other role. `GET /api/v1/contributor/articles` must return only the authenticated contributor's own articles — the UI must not attempt client-side filtering as a substitute for server-side data isolation.

## Out of scope for this story
- Pagination of the article list (v1)
- Search or filter controls on the dashboard
- Site-wide statistics or any other contributor's data
- Comment moderation surface

## Dependencies
- **Stories:** US-009 (Contributor article CRUD API) must be implemented first or mocked with a contract-accurate stub — provides `GET /api/v1/contributor/articles` and `POST /api/v1/contributor/articles/{id}/withdraw`. US-008 (Draft authoring UI) defines the editor routes the dashboard navigates to. US-006a (forced password change UI) must ship first — the dashboard is blocked until `must_change_password=False`.
- **Backend prereqs:** `GET /api/v1/contributor/articles` returning the contributor's own article list with `id`, `title`, `status`, `updated_at`, and `revision_notes` fields. `POST /api/v1/contributor/articles/{id}/withdraw` returning 200 on success.
- **Frontend prereqs:** Contributor auth guard capable of enforcing role and `must_change_password` checks on every route transition. Existing `AdminLayout.tsx` shell conventions to be reviewed — contributor layout follows the same shell but is role-scoped.
- **Data / config:** _None._

## Open questions for architect
_None._

## Open questions for designer
1. Does the contributor dashboard share the same layout shell as the admin dashboard (sidebar + top nav), or is it a distinct layout?
2. Status badge colour palette — what colours map to Draft / Submitted / Revisions Requested / Published? (Text labels confirmed; colour is supplementary only.)
3. Revision notes display — plain text in an expandable panel below the row, or a distinct visual treatment such as a highlighted callout box?

## Definition of Done
- [ ] All seven acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: dashboard renders within 1s, all a11y requirements confirmed via automated check and manual keyboard navigation
- [ ] Status badges confirmed to convey state via text label independent of colour
- [ ] "View feedback" toggle verified for correct `aria-expanded` and `aria-live` announcement
- [ ] "Withdraw" confirmation dialog verified for focus trap and focus return
- [ ] "View" links for published articles verified for descriptive `aria-label`
- [ ] Optimistic withdraw update and rollback exercised in QA; error toast confirmed on API failure
- [ ] Route guard verified: unauthenticated → login, wrong role → 403, `must_change_password=True` → `/contributor/change-password`
- [ ] Backend tests: happy path + error paths owned by US-009
- [ ] Frontend tests: all seven scenarios covered; empty state, loading skeleton, and error state each tested
- [ ] Data isolation verified: `GET /api/v1/contributor/articles` confirmed to return only the authenticated contributor's own articles
- [ ] OpenAPI types regenerated if the articles API contract changed
- [ ] Contributor can view dashboard, open revision notes, withdraw a submission, and navigate to the editor end-to-end on a fresh environment

---
id: US-008
epic: EPIC-002
title: Contributor Draft Authoring & Submission (UI)
domain: UI
status: draft
priority: P0
estimate: L
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-007, US-009]
tags: [contributor, editor, tiptap, draft, submission, autosave]
---

# Contributor Draft Authoring & Submission (UI)

## Story
**As a** contributor
**I want** to write, save, and submit an article using the rich-text editor
**So that** my work reaches the super-admin for review

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** The contributor has landed on their dashboard (US-007) and either clicked "New article" or an "Edit" action on an existing draft. The editor is the primary authoring surface — the only place a contributor creates content and triggers the editorial review cycle.
**Why now:** Without a functional editor and submission flow, contributors have no way to produce content, making the entire contributor onboarding pipeline inert. This story is P0 because no editorial moderation work can begin until contributors can submit drafts.

## Acceptance criteria (Given-When-Then)

### Scenario 1: New draft
- **Given** a contributor navigates to `/contributor/editor/new`
- **When** the editor loads
- **Then** an empty TipTap editor is shown with a title field
- **And** a draft record is created server-side on first keystroke or autosave (whichever comes first) — not on page load

### Scenario 2: Edit existing draft
- **Given** a contributor navigates to `/contributor/editor/{id}`
- **When** the draft exists and belongs to them
- **Then** the editor loads with the saved title and body content
- **And** drafts with `status="draft"` or `status="revisions_requested"` are fully editable
- **And** drafts with `status="submitted"` or `status="published"` are read-only

### Scenario 3: Submit for review
- **Given** the contributor clicks "Submit for review" on a draft with a non-empty title and body
- **When** they confirm the confirmation dialog
- **Then** `POST /api/v1/contributor/articles/{id}/submit` is called
- **And** the draft status updates to `"submitted"`
- **And** the contributor is navigated to `/contributor/dashboard`
- **And** a toast shows "Article submitted for review"

### Scenario 4: Submission cap reached
- **Given** the contributor already has 1 draft in `status="submitted"` or `status="revisions_requested"`
- **When** they are in the editor
- **Then** the "Submit for review" button is disabled with tooltip: "You already have a submission under review"
- **And** `aria-disabled="true"` is set on the button and the tooltip text is readable by screen readers

### Scenario 5: Empty title or body on submit
- **Given** the contributor clicks "Submit for review" with a blank title or empty body
- **When** client-side validation fires
- **Then** an inline error is shown on the empty field: "Title is required" or "Article body cannot be empty"
- **And** the form is not submitted

### Scenario 6: Autosave failure
- **Given** an autosave request fails due to a network error or 5xx response
- **When** the save attempt is made
- **Then** a warning banner appears: "Changes not saved — retrying…"
- **And** a manual "Save now" button becomes active
- **And** the banner clears on the next successful save

### Scenario 7: Unsaved changes on navigation
- **Given** the contributor has unsaved changes in the editor
- **When** they attempt to navigate away (back button, sidebar link, browser tab close)
- **Then** a confirmation dialog appears: "You have unsaved changes — leave anyway?"
- **And** if confirmed, navigation proceeds and changes are lost
- **And** if cancelled, they remain in the editor
- **And** the browser `beforeunload` event fires the system confirmation on tab or window close

## Behavioral contract

**Inputs:**

| Field | Required | Validation |
|-------|----------|------------|
| title | Yes | 1–200 characters, non-empty after trim |
| body (TipTap JSON) | Yes | Non-empty document (at least one non-whitespace node) |

**Editor states by draft status:**

| Draft status | Editor mode |
|---|---|
| `"draft"` | Fully editable |
| `"revisions_requested"` | Fully editable; revision notes shown above editor |
| `"submitted"` | Read-only; "Submit for review" button hidden |
| `"published"` | Read-only; "View published" link shown |

**Outputs / observable changes:**

- Save state indicator reflects current state: "Saving…" during in-flight request, "Saved" on success, "Not saved — retrying…" on failure
- On successful submit: draft status becomes `"submitted"`, contributor lands on `/contributor/dashboard`, toast "Article submitted for review" appears
- On read-only load: editor toolbar disabled or hidden; field inputs not interactive
- On `status="revisions_requested"`: admin revision notes rendered above the editor (read-only)

**Side effects:**

- Autosave: fires every 30 seconds while editor is active and has unsaved changes; debounced — does not fire if no changes have been made since the last successful save
- New draft creation: `POST /api/v1/contributor/articles` called on first save (not on page load)
- Submit: navigates contributor to `/contributor/dashboard` on success
- APIs consumed:
  - `POST /api/v1/contributor/articles` — create new draft on first save
  - `PATCH /api/v1/contributor/articles/{id}` — autosave and manual save
  - `POST /api/v1/contributor/articles/{id}/submit` — submit for review
  - `GET /api/v1/contributor/articles/{id}` — load existing draft

## Non-functional requirements

- **Performance:** Editor loads with existing draft content in < 1.5s on standard broadband. For new drafts, the empty editor shell is interactive within 1.5s of navigation.
- **Rate-limit behavior:** Not applicable to autosave or manual save (PATCH). If `POST /api/v1/contributor/articles/{id}/submit` returns 429, submission fails silently at the network level — show toast "Submission failed — please try again"; draft status unchanged; user stays in editor.
- **Accessibility:** WCAG 2.2 AA. Title field has a visible label. The TipTap editor region has `role="textbox"` and `aria-label="Article body"`. Inline validation error messages are linked to their fields via `aria-describedby`. Confirmation dialogs (submit, unsaved-changes) trap focus until dismissed and return focus to the triggering element on close. The disabled "Submit for review" button has `aria-disabled="true"` and its tooltip text is exposed to screen readers (not only visible on hover).
- **Error handling:** Network failure or 5xx on submit shows toast "Submission failed — please try again"; draft status is unchanged; user stays in editor. Autosave failure shows warning banner "Changes not saved — retrying…" and activates the manual "Save now" button; banner clears on next successful save. 403 on `GET /api/v1/contributor/articles/{id}` (accessing another contributor's draft) redirects to `/contributor/dashboard` with a toast "Article not found".
- **Offline / degraded:** If the backend is unreachable during autosave, the autosave failure path applies (banner + manual save button). If the backend is unreachable during manual save or submit, the same error handling as network failure on submit applies.
- **Security / privacy:** Route accessible only to role `contributor` with `must_change_password=False`. Redirect to `/contributor/change-password` if the flag is `True`. Redirect to login if unauthenticated. A contributor may only load or edit their own drafts — a 403 from the API on `GET /api/v1/contributor/articles/{id}` is treated as not found and redirected away. No client-side filtering is used as a substitute for server-side data isolation.

## Out of scope for this story
- Image or file uploads in the editor (v1)
- Draft version history
- Co-editing or peer visibility of drafts
- Tags, categories, or metadata fields beyond title and body (v1)

## Dependencies
- **Stories:** US-009 (Contributor article CRUD + submission API) must ship first or be mocked with a contract-accurate stub — provides all four API endpoints consumed here. US-007 (Contributor dashboard) must ship first — the editor navigates back to the dashboard on submit, and the dashboard links to the editor routes.
- **Backend prereqs:** `POST /api/v1/contributor/articles`, `PATCH /api/v1/contributor/articles/{id}`, `POST /api/v1/contributor/articles/{id}/submit`, and `GET /api/v1/contributor/articles/{id}` — all scoped to the authenticated contributor and defined in US-009 and US-012.
- **Frontend prereqs:** Existing `RichEditor.tsx` component — reused as-is, not rebuilt. Contributor auth guard enforcing role and `must_change_password` checks on every route transition.
- **Data / config:** _None._

## Open questions for architect
_None._

## Open questions for designer
1. Revision notes placement — shown above the editor or in a sidebar panel when `status="revisions_requested"`?
2. Read-only state visual treatment — greyed-out editor fields, or a banner above the editor explaining why it is read-only?
3. Save state indicator placement — top of editor, bottom toolbar, or floating?
4. "Submit for review" — primary CTA button placement in the editor toolbar or a fixed footer bar?

## Definition of Done
- [ ] All seven acceptance scenarios pass (automated where practical)
- [ ] NFRs verified: editor loads within 1.5s with existing content, all a11y requirements confirmed via automated check and manual keyboard navigation
- [ ] Autosave fires every 30s when changes exist; confirmed silent (no network call) on no-change intervals
- [ ] Save state indicator transitions ("Saving…" → "Saved" → "Not saved — retrying…") verified in QA
- [ ] Submission cap disabled state verified: button disabled with `aria-disabled="true"` and tooltip text readable by screen reader
- [ ] Inline validation errors linked to fields via `aria-describedby` and confirmed to announce correctly
- [ ] Confirmation dialogs (submit, unsaved-changes) verified for focus trap and focus return to triggering element
- [ ] `beforeunload` event fires system confirmation on tab/window close with unsaved changes
- [ ] 403 on draft load redirects to `/contributor/dashboard` with "Article not found" toast; no partial content shown
- [ ] Read-only states for `status="submitted"` and `status="published"` verified — editor non-interactive, "Submit" hidden
- [ ] Revision notes rendered above editor for `status="revisions_requested"` drafts
- [ ] Route guard verified: unauthenticated → login, wrong role → 403, `must_change_password=True` → `/contributor/change-password`
- [ ] Backend tests: happy path + error paths owned by US-009
- [ ] Frontend tests: all seven scenarios covered; autosave, read-only states, and error paths each tested
- [ ] OpenAPI types regenerated if the articles API contract changed
- [ ] Contributor can create a new draft, autosave, and submit end-to-end on a fresh environment

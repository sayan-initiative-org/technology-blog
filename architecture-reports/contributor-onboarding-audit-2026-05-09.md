# Contributor Onboarding & Moderation — Requirements Audit
**Date:** 2026-05-09  
**Scope:** All 14 user stories in EPIC-002 (6 UI, 6 backend, 1 cross-cutting + EPIC itself)  
**Verdict:** CONDITIONAL GO — core pipeline functional, 8 gaps requiring action before ship

---

## Summary

The full contributor onboarding pipeline (apply → admin reviews → account provisioned → contributor writes & submits → admin approves/requests revisions → published) is structurally implemented and wired end-to-end. Most P0 acceptance criteria are met. The gaps below are **real defects or compliance misses**, not wishlist items.

---

## Story-by-story audit

### US-001 — Contributor Signup Form (UI)

**File:** `frontend/src/routes/BecomeContributorPage.tsx`

| Criterion | Status | Note |
|-----------|--------|------|
| Happy path — success state + field clear | ✅ | `setSubmitted(true)` replaces form |
| Required-field inline errors + `aria-describedby` | ❌ GAP | Error shown as a single banner, not per-field with `aria-describedby` linkage |
| Focus moves to first invalid field on submit | ❌ GAP | Not implemented |
| 409 cooldown — shows reapply date | ⚠️ PARTIAL | Generic `err.message` shown — backend does include the date in the message, so it passes through, but no distinction between cooldown vs. duplicate-pending |
| 409 duplicate pending — distinct message | ⚠️ PARTIAL | Same single error banner — no code-based branching |
| 429 — submit button disabled | ❌ GAP | No 429 handling — error shows but button is not disabled for the session |
| Network failure — form data preserved | ✅ | `onError` shows message without clearing fields |
| Min-length validation (bio ≥ 50, reason ≥ 50) | ✅ | Client-side guard present |
| Name max 100 chars, links ≤ 3, https validation | ⚠️ PARTIAL | `maxLength={120}` for name (spec says 100); no URL format validation on links/sample_url |
| `aria-live` loading region | ❌ GAP | Button text changes ("Submitting…") but no `aria-live` region announced |
| Responsive ≥ 320px | ✅ | Grid layout is responsive |

**Verdict:** 4 gaps — per-field validation errors with `aria-describedby`, focus management, 429 button disable, and `aria-live` loading region.

---

### US-003 — Super-admin Signup Queue (UI)

**File:** `frontend/src/routes/admin/AdminApplicantsPage.tsx`

| Criterion | Status | Note |
|-----------|--------|------|
| Table with name, email, applied date, expand toggle | ✅ | |
| Sorted newest-first | ⚠️ UNVERIFIED | Sort order depends on `GET /admin/contributor-applications` backend sort — backend returns oldest-first per the endpoint docstring |
| Expand: bio, reason, links (clickable), sample URL | ✅ | `ExternalLink` icons with `aria-label` |
| Approve + Reject buttons in panel | ✅ | |
| Approve → confirmation dialog → row removed → toast | ✅ | Toast: "Application approved — account created" + temp_password for 15s |
| Reject → confirmation dialog → row removed → toast | ✅ | |
| Empty state "No pending applications" | ✅ | |
| API error on load → error + Retry | ✅ | |
| Optimistic removal + row restore on error | ✅ | |
| `role="table"`, `aria-expanded`, `aria-live` on panel | ✅ | |
| Confirmation dialog focus trap | ✅ | Shadcn AlertDialog handles this |
| External links `aria-label` (opens in new tab) | ✅ | |
| Super-admin only route guard | ✅ | `AdminLayout` checks `role !== 'admin' && role !== 'super_admin'` |

**GAP:** The backend `list_applications` endpoint returns `oldest first` (docstring says "oldest first"). The spec says **newest-first**. The frontend does no client-side sort — it relies on the backend order. The displayed order will be oldest-first, violating Scenario 1.

**Verdict:** 1 gap — sort order mismatch (either backend or frontend needs fixing).

---

### US-006a — First-Login Forced Password Change (UI)

**File:** `frontend/src/routes/contributor/ContributorChangePasswordPage.tsx`  
**Guard:** `frontend/src/routes/contributor/ContributorLayout.tsx`

| Criterion | Status | Note |
|-----------|--------|------|
| Redirected to `/contributor/change-password` post-login if `must_change_password=True` | ✅ | `ContributorLayout` checks `mustChangePassword` and redirects |
| All other contributor routes blocked until changed | ✅ | Route guard in `ContributorLayout` |
| Passwords mismatch → inline error on confirm field | ⚠️ PARTIAL | Error shown in banner, not on the confirm field specifically; no focus movement to confirm |
| Weak password → inline error on new_password field | ⚠️ PARTIAL | Only checks length ≥ 8; spec requires uppercase, digit, special char. `RULES` array only has the length check |
| Success → redirect to contributor dashboard | ✅ | Navigates to `/contributor` |
| Expired temp password → login page shows specific message | ❌ GAP | Login page (`LoginPage.tsx` not audited here) — needs to distinguish `temp_password_expired` 401 |
| Skip attempt → redirect back to change-password | ✅ | |
| Password visibility toggle with `aria-pressed` | ❌ GAP | No visibility toggle implemented |
| `aria-describedby` on error fields | ❌ GAP | Error is a banner `role="alert"`, not linked to fields |
| Old JWT discarded, new JWT stored on success | ✅ | `setSession(data.token, ...)` replaces token |

**Verdict:** 3 gaps — password strength rules incomplete (missing uppercase/digit/special), no visibility toggle, error not linked to fields via `aria-describedby`. Expired temp password login-page handling unverified.

---

### US-007 — Contributor Dashboard (UI)

**File:** `frontend/src/routes/contributor/ContributorDashboardPage.tsx`

| Criterion | Status | Note |
|-----------|--------|------|
| Drafts list with title, status badge, updated_at | ✅ | |
| Status badge text labels (not color-only) | ✅ | `STATUS_LABELS` record |
| "revisions_requested" shows "View feedback" toggle | ❌ GAP | Dashboard shows revision notes inline in the card body — there is no expand/collapse toggle with `aria-expanded`. Spec requires an expandable "View feedback" toggle |
| Sorted by `updated_at` descending | ⚠️ UNVERIFIED | Backend sort order not audited for contributor articles |
| Empty state with "You haven't written anything yet" | ❌ GAP | Empty state copy is "No articles yet. Start writing your first draft." — does not match spec |
| "Write your first article" CTA | ⚠️ PARTIAL | Button exists but says "Create draft" not "Write your first article" |
| Edit action for draft/revisions_requested | ✅ | |
| Withdraw + confirmation dialog | ⚠️ PARTIAL | Withdraw button exists but has no confirmation dialog — it calls the API directly |
| Withdraw toast "Submission withdrawn" | ❌ GAP | No toast on withdraw — `onSuccess` only invalidates the query; no success feedback shown |
| API error on load → error + Retry | ❌ GAP | `isLoading` spinner is shown; no error state/Retry button for load failures |
| Skeleton rows with `aria-busy` | ❌ GAP | Loading is a spinner, not skeleton rows |
| "View" link for published articles carries descriptive `aria-label` | ⚠️ PARTIAL | Button says "View" with no `aria-label` |
| Optimistic withdraw badge update | ❌ GAP | No optimistic update — badge changes only after query invalidation/refetch |

**Verdict:** 5+ gaps — no expandable revision notes toggle, empty state copy mismatch, withdraw missing confirmation dialog + toast + optimistic update, no error/Retry on load failure, no skeleton rows.

---

### US-008 — Contributor Draft Authoring & Submission (UI)

**File:** `frontend/src/routes/contributor/ContributorEditorPage.tsx`

| Criterion | Status | Note |
|-----------|--------|------|
| New draft: empty editor + title field | ✅ | |
| Draft created on first save, not on page load | ✅ | `createMutation` called from save/autosave only |
| Edit existing: loads saved title + body | ✅ | |
| draft/revisions_requested fully editable | ✅ | |
| submitted/published read-only | ✅ | `isReadOnly` flag |
| Submit for review → navigate to dashboard | ✅ | |
| Submit toast "Article submitted for review" | ❌ GAP | `submitMutation.onSuccess` just navigates; no toast shown |
| Submission cap — disabled button with tooltip + `aria-disabled` | ❌ GAP | No cap check in editor; button is only disabled if `!articleId`. The spec requires checking if contributor has an active submission |
| Empty title/body client-side validation | ❌ GAP | No client-side validation before submit — will get backend 422 |
| Autosave failure → banner "Changes not saved — retrying…" | ❌ GAP | `saveMutation.onError` shows a local `toast` string but no persistent banner; no "Save now" button appears |
| Unsaved changes dialog on navigate (in-app) | ❌ GAP | `beforeunload` fires for tab close; but there is no React Router navigation guard (prompt) for in-app back navigation |
| `beforeunload` for tab/window close | ✅ | |
| Revision notes shown above editor | ✅ | Amber callout box |
| 403 on draft load → redirect + "Article not found" toast | ❌ GAP | Error is not handled — query error is swallowed |
| Autosave every 30s when dirty | ✅ | `AUTO_SAVE_MS = 30_000` |
| Route: `/contributor/editor/new` | ❌ GAP | App.tsx registers `/contributor/articles/new`, not `/contributor/editor/new`. Spec says `/contributor/editor/{id}` |

**Verdict:** 6 gaps — no submit toast, no submission cap check, no client-side title/body validation, autosave failure has no persistent banner, no in-app navigation guard, route path mismatch (`/articles/new` vs `/editor/new`).

**Note on route:** The spec says `/contributor/editor/new` and `/contributor/editor/{id}`. The implementation uses `/contributor/articles/new` and `/contributor/articles/:id/edit`. The dashboard links to `/contributor/articles/${id}/edit` so these are internally consistent — but they diverge from the spec. This is a spec/implementation alignment gap that needs a decision.

---

### US-010 — Super-admin Submission Review Queue (UI)

**File:** `frontend/src/routes/admin/AdminSubmissionsPage.tsx`

| Criterion | Status | Note |
|-----------|--------|------|
| Table: contributor name, article title, submitted date, expand toggle | ⚠️ PARTIAL | Shows `author_id` (UUID) instead of contributor name — no join in backend schema |
| Sorted oldest-first | ✅ | Backend returns oldest-first per docstring |
| Expand: read-only body, contributor name, Approve + Request Revisions | ⚠️ PARTIAL | Body and buttons ✅; contributor name shows UUID |
| Approve → confirmation dialog → row removed → toast | ✅ | |
| Request Revisions → notes field inline → submit → row removed → toast | ✅ | |
| Notes empty validation + inline error | ✅ | |
| Empty queue state | ✅ | |
| API error on load → error + Retry | ✅ | |
| Optimistic row removal + restore on failure | ✅ | |
| `role="table"`, `aria-expanded`, `aria-live` panel | ✅ | |
| Notes textarea `aria-required`, `aria-describedby` | ✅ | Uses `useId()` |
| Read-only body `aria-label`, `aria-readonly` | ✅ | |
| Character count when ≤200 chars remaining | ✅ | |
| Confirmation dialog focus trap | ✅ | Shadcn AlertDialog |

**Verdict:** 1 gap — contributor name shows UUID instead of display name. Backend `SubmissionSchema` only returns `author_id`. Requires a backend schema change to join contributor name.

---

## Backend story audit

### US-002 — Signup Application API
**File:** `backend/app/api/v1/contributor_signup.py`

✅ All acceptance criteria met: 201 happy path, 409 cooldown with date, 409 duplicate pending, 429 via slowapi rate limiter (5/hour), status=pending created, no account created.

**Minor gap:** `name` allows `min_length=1` in pydantic but spec says 2–100 chars. Backend has `max_length=120` for name (spec says 100).

---

### US-004 — Signup Approve/Reject API
**File:** `backend/app/api/v1/admin_contributors.py`

✅ Approve provisions account, returns `temp_password` once, sets 72h TTL, `must_change_password=True`. Reject sets `rejected_at`, allows reapply after 60 days. Cooldown enforcement is in US-002 (at application submission time). 409 on already-actioned. Super-admin guard via `require_super_admin`.

---

### US-005 — Contributor Account Provisioning
**File:** `backend/app/api/v1/admin_contributors.py` (same approve endpoint)

✅ bcrypt hash via `hash_password`, `must_change_password=True`, `temp_password_expires_at = now + 72h`. `regenerate-password` endpoint also present.

**Constraint note:** No email delivery — super-admin sees temp_password in the UI toast (15s duration). This matches the epic constraint: "super-admin manually shares temp password out-of-band."

---

### US-006b — First-Login Forced Password Change API
**File:** `backend/app/api/v1/auth.py` — `POST /auth/contributor/change-password`

✅ Issues new JWT, clears `must_change_password`, validates via `require_contributor_or_change_password` (allows mcp=True through). Returns `AuthResponse` with `must_change_password` in the response.

**Gap:** No strength validation beyond length on the backend side — `ChangePasswordRequest` schema not audited here. The frontend only checks length ≥ 8; if the backend also only checks length, the spec requirement for uppercase/digit/special char is unmet at both layers.

---

### US-009 — Contributor Article CRUD & Submission API
**File:** `backend/app/api/v1/contributor_articles.py`

✅ CRUD (create, read, update, delete-draft-only), submit (draft → submitted, enforces 1-active-submission cap), withdraw (submitted → draft). Data isolation: `get_contributor_article(db, article_id, current_user.id)` — returns 403 for wrong owner.

---

### US-011 — Super-admin Approve/Request-Revisions API
**File:** `backend/app/api/v1/admin_articles.py` (submissions section)

✅ `GET /admin/submissions`, `POST /admin/submissions/{id}/approve` (→ published), `POST /admin/submissions/{id}/request-revisions` (→ revisions_requested with notes). Notes truncated to 2000 chars server-side. 404 if not in submitted state.

---

### US-012 — Role-Based Access Enforcement
**File:** `backend/app/dependencies.py`

✅ `require_admin` (admin + super_admin), `require_super_admin` (super_admin only), `require_contributor` (contributor only, blocks mcp=True), `require_contributor_or_change_password` (allows mcp=True — used only on change-password endpoint).

**Gap noted in EPIC open question:** `AdminLayout` checks `role !== 'admin' && role !== 'super_admin'` — this means both admin and super_admin can access all admin routes. The submission queue is gated by `require_super_admin` on the backend, so the backend is correctly gated; the frontend doesn't further restrict the submissions page to super_admin only. This is acceptable since the backend enforces it, but the nav items are already conditionally shown for `isSuperAdmin` only.

---

## Cross-cutting gaps

| # | Gap | Severity | Affects |
|---|-----|----------|---------|
| G1 | `BecomeContributorPage`: per-field `aria-describedby` errors + focus management missing | Medium | US-001 a11y |
| G2 | `BecomeContributorPage`: 429 doesn't disable submit button | Low | US-001 NFR |
| G3 | US-003 applicants queue sorted oldest-first (backend), spec says newest-first | Medium | US-003 Scenario 1 |
| G4 | `ContributorChangePasswordPage`: only checks length ≥ 8, not uppercase/digit/special | High | US-006a security |
| G5 | `ContributorChangePasswordPage`: no password visibility toggle with `aria-pressed` | Low | US-006a a11y |
| G6 | `ContributorDashboardPage`: no expandable "View feedback" toggle for revision notes | Medium | US-007 Scenario 2 |
| G7 | `ContributorDashboardPage`: withdraw missing confirmation dialog + optimistic update + success toast | Medium | US-007 Scenario 6 |
| G8 | `ContributorDashboardPage`: no error/Retry on load failure; no skeleton rows | Medium | US-007 Scenario 7 |
| G9 | `ContributorEditorPage`: submit → no toast "Article submitted for review" | Low | US-008 Scenario 3 |
| G10 | `ContributorEditorPage`: no submission cap check in editor (disabled button with tooltip) | Medium | US-008 Scenario 4 |
| G11 | `ContributorEditorPage`: no client-side title/body validation before submit | Low | US-008 Scenario 5 |
| G12 | `ContributorEditorPage`: autosave failure shows ephemeral toast not persistent banner | Low | US-008 Scenario 6 |
| G13 | `ContributorEditorPage`: no in-app navigation guard (only `beforeunload`) | Low | US-008 Scenario 7 |
| G14 | `AdminSubmissionsPage`: shows `author_id` UUID instead of contributor display name | Medium | US-010 Scenario 1+2 |
| G15 | Route path discrepancy: spec says `/contributor/editor/*`, impl uses `/contributor/articles/*` | Low | US-008 (spec alignment) |

---

## Priority ranking for fixes

**Must fix before ship (breaks core acceptance criteria or security):**
- **G4** — Password strength rules incomplete. Backend `ChangePasswordRequest` schema likely also only checks length. Fix both layers.
- **G7** — Withdraw has no confirmation dialog or feedback — a bare destructive action with no guard.
- **G8** — Dashboard load failure is invisible to the user (spinner never resolves to error state).

**Should fix (user-visible behavioral gaps):**
- **G3** — Sort order mismatch on applicants queue (oldest vs newest first).
- **G6** — Revision notes in dashboard have no expand/collapse toggle; notes shown unconditionally (minor UX deviation, not broken).
- **G10** — Submission cap not enforced in editor UI; backend enforces it but the user gets a 422 with no pre-flight warning.
- **G14** — UUIDs shown in submissions queue instead of contributor names.
- **G9** — No toast on submit (contributor gets no feedback that submission succeeded before dashboard redirect).

**Nice to fix (a11y NFRs and polish):**
- G1, G2, G5, G11, G12, G13, G15

---

## Architecture observations (not defects)

1. **`adminGetPendingApplicationsCount` and `adminGetSubmissionsCount`** fetch the full list to count — two extra full-list requests per 60s polling cycle. Acceptable at v1 scale; add dedicated count endpoints if list grows.

2. **`admin_token` legacy shim in `require_admin`** — the static `ADMIN_TOKEN` header path bypasses JWT auth entirely. Fine for the admin area but the `super_admin` routes correctly reject it. No action needed but worth documenting for future auth cleanup.

3. **super_admin promotion at startup** — `_promote_super_admin()` is an idempotent lifespan hook. Correct approach given the open question in the EPIC. Closes EPIC open question #5.

4. **No `author_name` in `SubmissionSchema`** — backend returns `author_id` only. A follow-up `JOIN` to `users` table in the query or adding `author_name` to the schema is the fix for G14. Low risk to add to `article_dao.get_submitted_articles`.

Saved to `architecture-reports/contributor-onboarding-audit-2026-05-09.md`.

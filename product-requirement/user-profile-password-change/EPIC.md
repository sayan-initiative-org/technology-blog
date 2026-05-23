---
id: EPIC-003
title: User Profile & Password Change
status: draft
owner: sayan.official87@gmail.com
created: 2026-05-23
updated: 2026-05-23
priority: P1
tags: [auth, profile, password, admin, super_admin, session]
---

# User Profile & Password Change

## Persona
**Name:** Logged-In Platform User (admin / super_admin)
**Role & context:** Operates the technology blog platform post-login — managing content, reviewing contributions, and performing editorial or administrative actions. Contributors are the highest-frequency users; admins are second. All three roles (admin, super_admin, contributor) arrive after authentication. This epic covers admin and super_admin exclusively; contributor already has a settings page (ContributorSettingsPage). Reader (role=user) is out of scope.
**Technical comfort:** Medium — comfortable with web forms and standard account-management flows; not expected to understand token mechanics.
**What they're measured on:** Platform stability and content quality; they are accountable if credentials are compromised.

## User journey
**Broader workflow:** User is logged into the blog platform, managing content or monitoring editorial activity.
**Just before this feature kicks in, the persona is:** Deciding to rotate credentials or verify their account details — triggered by a security hygiene habit, a suspected exposure, or an onboarding checklist.
**Just after, the persona is:** Returned to their previous workflow with no friction and no session disruption (beyond the controlled re-login caused by session invalidation).
**Frequency:** Low — once a month at most.

## Problem statement
Today, admin and super_admin users have no in-platform path to view their profile details or change their password. The ContributorSettingsPage exists for the contributor role but there is no equivalent surface for the two privileged roles. If an admin wants to rotate credentials they must either ask another admin to intervene or resort to a database-level reset — both paths are slow, friction-heavy, and represent a security gap.

This is an observable gap: the SiteHeader offers no user-menu entry point for account management, and no `/profile` or `/settings` route exists for admin or super_admin. The absence is noticeable enough that users expect it and will raise support requests when it is missing.

## Outcome & success signals
**Outcome:** Any logged-in admin or super_admin can view their profile (name, email) and change their password without leaving the platform or needing another admin's help.

**Success signals:**
- Behavioral — Admin and super_admin users now self-serve credential rotation end-to-end within the platform instead of requesting out-of-band resets.
- Quantitative — Password change completes without error for standard cases; zero support requests about "how do I change my password" post-launch (not measured in v1 beyond qualitative monitoring).
- Qualitative — Feature is discoverable from the site header without prompting; users find the entry point on first look.

## USP — why this feels different for the persona
Unlike a bolt-on settings page that requires navigation away from current work, the user menu in the SiteHeader makes the profile entry point persistently visible from anywhere in the platform. The password change form uses real-time strength feedback tied to the same four-rule RULES pattern already familiar from the contributor flow, so privileged users get a consistent, reassuring experience rather than an afterthought form. Session invalidation is handled server-side via token_version — the user does not need to manually log out of other sessions; security is enforced automatically.

## Scope
**In scope:**
- Profile view: display name and email (read-only) for admin and super_admin roles.
- Password change form: current password + new password + confirm new password fields.
- Real-time password strength indicator enforcing 4 rules: minimum 8 characters, at least one uppercase letter, at least one digit, at least one special character.
- Inline success and error feedback with no page reload.
- SiteHeader user menu with "Profile" and "Log out" items, visible to admin and super_admin.
- Server-side session invalidation via token_version increment on password change; stale JWTs receive a 401.

**Out of scope (explicit):**
- Editing name or email — read-only in v1 to avoid email-verification complexity.
- Email-verification flow — depends on a transactional email service not yet scoped.
- Avatar or profile photo — design and storage not scoped for v1.
- Two-factor authentication — separate epic and infrastructure.
- Forgot-password from logged-out state — separate flow, different surface.
- Role-specific profile fields — no role-specific metadata to display in v1.
- Reader (role=user) password change — out of scope per persona definition.

## Constraints
- **Platform:** OpenRouter free-tier LLMs (~20 req/min, 50–1000/day; latency 1–30s; fallback chain required) — not applicable to this epic; no LLM calls are made.
- **Stack:** React + Shadcn + TypeScript (frontend); FastAPI + pydantic v2 (backend).
- **Team:** Small team; avoid solutions requiring dedicated platform engineering.
- **Auth convention:** All new endpoints require a valid JWT; role must be admin or super_admin; existing `get_current_user` dependency is the enforcement point.
- **Security convention:** Passwords are never logged; bcrypt SHA-256 prehash follows the existing `security.py` convention.
- **Rate limiting:** Password-change endpoint capped at 5 attempts per user per 15 minutes using the existing `rate_limit.py` mechanism.
- **Error format:** All API errors use the existing `{code: str, message: str}` envelope.
- **DB migration:** The `token_version` column migration must be deployed before US-001 and US-002 can go live; this is a zero-downtime migration (DEFAULT 0; existing JWTs treated as tv=0).
- **Accessibility:** WCAG 2.2 AA across all UI stories.

## Dependencies
- **Upstream (must exist first):**
  - `GET /auth/me` endpoint (existing) — profile data source.
  - `POST /auth/login` endpoint (existing) — referenced for re-authentication pattern.
  - `useAuth` hook (existing) — session state on the frontend.
  - `SiteHeader` component (existing) — extended in US-004.
  - `ContributorSettingsPage` (existing) — RULES pattern and UI conventions to reuse.
  - `token_version` DB migration — must precede US-001 and US-002 deployment.
  - Shadcn `DropdownMenu` component — used in US-004.
- **Downstream (this unblocks):** _None._
- **External:** _None._

## Open questions for architect
1. Should token_version validation inside `get_current_user` apply globally to all routes, or should it be opt-in per route? Global enforcement is safer but may require coordinated rollout with the migration.
2. Is the zero-downtime migration safe — specifically, adding the `token_version` column with `DEFAULT 0` so that existing JWTs (which carry no `tv` claim) are treated as tv=0 and remain valid until the user next changes their password?
3. Is `AsyncSession` + `flush()` sufficient to guarantee atomicity for the combined `password_hash` update and `token_version` increment, or is an explicit transaction boundary needed?

## Open questions for designer
1. Profile card layout — should name and email be stacked (name above email) or displayed as inline label/value pairs?
2. Strength checklist position — should the four-rule checklist appear below the new-password field inline, or in a tooltip/popover attached to the field?
3. Entry point URL — `/profile` or `/settings`?
4. SiteHeader trigger affordance — name text only, avatar initials, or icon + name?
5. Unauthenticated header state — should it show "Log in" only, or "Log in" + "Sign up"?
6. Role-specific shortcuts in the dropdown — for example, an "Admin panel" link for admin and super_admin roles?

## Glossary
- **token_version (tv):** Integer counter on the `users` table, incremented on each password change. Embedded as a `tv` claim in the JWT. A mismatch between the JWT's `tv` and the database value results in a 401 response, invalidating stale sessions.
- **must_change_password (mcp):** Existing boolean flag on the `users` table used for the contributor first-login forced-change flow. Not used in this epic.
- **RULES:** Array of four password-strength predicate objects shared between `ContributorSettingsPage` and the new ProfilePage. Each rule has a label and a test function. Reused, not duplicated.

## Stories in this epic
- [US-001 — Authenticated profile & password-change API (admin/super_admin)](backend/US-001-update-password-api.md) — P1 — REST endpoints: GET /users/me (profile) and PATCH /users/me/password (change password) for admin and super_admin roles.
- [US-002 — Session invalidation via token_version on password change](backend/US-002-session-invalidation-token-version.md) — P1 — DB migration adding token_version column; middleware to reject JWTs with a stale tv claim.
- [US-003 — Profile & password-change page (admin/super_admin roles)](ui/US-003-profile-page.md) — P1 — React page rendering read-only profile card and password-change form with real-time strength indicator and inline feedback.
- [US-004 — SiteHeader user menu entry point](ui/US-004-site-header-user-menu.md) — P1 — Shadcn DropdownMenu in the SiteHeader exposing Profile and Log out actions for admin and super_admin.

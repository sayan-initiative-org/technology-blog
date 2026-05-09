---
id: EPIC-002
title: Curated Contributor Onboarding & Editorial Moderation
status: draft
owner: sayan.official87@gmail.com
created: 2026-05-08
updated: 2026-05-08
priority: P0
tags: [contributor, moderation, onboarding, editorial, multi-author]
---

# Curated Contributor Onboarding & Editorial Moderation

## Persona
**Name:** Aspiring Voice
**Role & context:** Early-career engineer, recent grad, or career-switcher in tech. Has 0–1 years of public writing experience. May have a personal blog, a half-active dev.to profile, or just LinkedIn. Posts a few drafts a year. Wants editorial credibility — their first byline on a curated publication. Not looking to build their own platform; looking to be associated with one.
**Technical comfort:** Medium — comfortable with web forms and rich-text editors; not a developer workflow.
**What they're measured on:** Getting a live byline on a curated publication with editorial standards behind it.

Secondary persona — **Super-admin:** Singleton editor (`sayan.banerjee87@gmail.com`, matched via `SUPER_ADMIN_EMAIL` env var). Reviews queues weekly, notification-driven. Currently the only author on the blog. Measured on editorial quality and publication cadence.

## User journey
**Broader workflow:** Potential contributor finds the blog via a post they liked or a "write for us" CTA. They want association with a curated publication, not to build their own platform.
**Just before this feature kicks in, the persona is:** Reading a post or scrolling the homepage; sees "Become a contributor" link and clicks it.
**Just after, the persona is:** Has a live byline on the publication — a first article published under their name on a site they did not create.
**Frequency:** Contributor — monthly-ish (log in, work a draft, submit, wait, revise, publish). Super-admin — signup queue checked weekly; submission queue 1–2× per week.

## Problem statement
The blog is a single-author site. Post volume and topical range are capped by one person's bandwidth. Opening contributions without controls dilutes editorial voice and quality. Opening them without a feedback loop burns contributors out after a single rejection — they disappear and the pipeline dries up.

No mechanism exists today to vet contributors, manage submissions, or gate articles before publication. The gap is structural: there is no path from "interested visitor" to "vetted contributor with a live byline" that preserves the super-admin's editorial control at every stage.

## Outcome & success signals
**Outcome:** Blog evolves from a solo site to a curated multi-author publication. Super-admin retains full editorial control over who writes and what ships.

**Success signals:**
- Behavioral — Aspiring Voice applies, is approved, writes a draft, submits it, receives structured feedback if it needs work, revises, and publishes — without contacting the super-admin directly at any step.
- Quantitative — ≥1 published article by a non-admin author per active month; 0 unauthorized publishes (no article goes live without explicit super-admin approval); a contributor whose first submission is revision-requested resubmits ≥1 time.
- Qualitative — Contributors report that a revision request felt like editorial guidance, not a rejection; super-admin reports that the queue workflow fits within a weekly review session.

## USP — why this feels different for the persona
A curated publication where every contributor is vetted by a human editor and every post is read before going live. Rejection is replaced by revision-with-notes — contributors leave the loop having learned something about their writing. For Aspiring Voices, the value is the first time someone with editorial standards reads their work and helps them ship it. That experience is not available on open platforms like dev.to or Medium, where no one reads your draft before it lands.

## Scope
**In scope:**
- Public contributor signup form (required: name, email, bio, reason to contribute; optional: links, sample/portfolio URL)
- Super-admin signup queue: view applicant details, approve or reject with optional notes
- Rejected signup: not terminal — same email may reapply after a 60-day cooldown
- Approval flow: provisions `role="contributor"` account, generates bcrypt-hashed temp password, emails credentials to contributor
- Temp password: 72-hour TTL, single-use (forced change on first login)
- Contributor dashboard: scoped to own drafts, submissions, published articles, and revision notes — no site-wide data visibility
- Contributor draft authoring via TipTap rich-text editor (same component reused from admin)
- Draft states: `draft` → `submitted` → `revisions_requested` → `submitted` (resubmit) → `published`
- Contributor may withdraw a submitted draft (returns to `draft`)
- 1 active submission cap per contributor (1 draft in `submitted` or `revisions_requested` at a time)
- Super-admin submission queue: view submitted drafts, act with approve or request-revisions
- Approve action: publishes the article under the contributor's byline
- Request-revisions action: returns draft to contributor with plain-text notes
- Role enforcement: super-admin gated by `SUPER_ADMIN_EMAIL` env var; contributor endpoints scoped to own data only
- Account deletion: synchronously unpublishes all of that contributor's articles

**Out of scope (explicit):**
- Community surfaces: no contributor profiles, peer comments, or cross-contributor dashboard visibility — keeps v1 scope tight and avoids community moderation complexity
- Multiple super-admins or admin delegation — singleton editor model is intentional for v1
- Magic-link or passwordless activation — temp password path chosen; passwordless adds auth infrastructure not yet present
- Hard-reject of submitted articles (approve or request-revisions only) — hard rejection is terminal and burns contributors; revision loop is the editorial model
- Comment moderation — already exists in admin dashboard, unchanged
- Contributor-to-contributor messaging or notifications — out of scope for editorial v1
- Inline editorial annotation on drafts — feedback is a single plain-text notes field; inline annotation requires a more complex editor integration
- Public author profile pages — deferred; publication credibility is delivered via byline on the article itself

## Constraints
- **Platform:** OpenRouter free-tier LLMs (~20 req/min, 50–1000/day; latency 1–30s; fallback chain required) — applies to any AI-assisted features if added; not on the critical path for v1
- **Stack:** React + Shadcn + TypeScript (frontend); FastAPI + pydantic v2 (backend)
- **Team:** Small team; avoid solutions requiring dedicated platform engineering
- **Email delivery:** No automated email — super-admin manually shares temp password out-of-band. Temp password shown once in the approval dialog (copy-to-clipboard); regenerable via admin UI if missed
- **Role enforcement:** `SUPER_ADMIN_EMAIL` must be loaded from env var, never hardcoded in source
- **Temp password:** bcrypt-hashed at rest, single-use, 72-hour TTL — no exceptions
- **Article unpublish on account deletion:** Synchronous, not async/background — must complete in the same request/transaction
- **Rate limiting:** Signup form endpoint capped at ≤5 submissions per IP per hour

## Dependencies
- **Upstream (must exist first):** Existing `User` model with `role` column (needs `"contributor"` as a valid value and a `"super_admin"` check pattern); existing `Article` model with `status` column (needs `"submitted"` and `"revisions_requested"` states, plus `author_id` FK); existing `RichEditor.tsx` (TipTap) reused for contributor draft editor; `SUPER_ADMIN_EMAIL` env var added to `app/core/config.py`; transactional email delivery mechanism
- **Downstream (this unblocks):** Public author profile pages (deferred to v2); contributor analytics; multi-editor delegation
- **External:** Transactional email provider (service TBD — see open question for architect #3)

## Open questions for architect
1. **Role taxonomy migration:** Existing `role="admin"` (bootstrap first-user) vs new `role="super_admin"` (email-gated singleton). Does the `require_admin` dependency get updated or replaced? Does the existing admin user get a one-time role migration script?
2. **`author_id` on Article:** Should this be a nullable FK to `users.id`? What is the correct behavior for existing articles (admin-authored, no `author_id`) — leave null, backfill with admin user ID, or a sentinel value?
3. **Email delivery mechanism:** No transactional email exists today. What service or pattern is used for temp-password delivery? (Affects US-005 scope significantly — blocks contributor activation path.)
4. **Temp password generation:** Plain random string or structured token? What length and charset requirements are acceptable?
5. **`SUPER_ADMIN_EMAIL` bootstrap:** Should a management CLI command or provisional API seed the super-admin role on first deploy, or is the email check purely a runtime comparison with no DB role change required?

## Open questions for designer
1. Contributor dashboard information hierarchy — what does "home" look like for a contributor who has 0 drafts vs 1 submitted vs 1 in revision-requested state?
2. "Revision notes" display — how are the super-admin's plain-text notes surfaced in the contributor's view of their draft? Inline? Sidebar? Alert banner?
3. First-login password change screen — should feel like a welcome moment, not a security chore. What is the tone and layout?
4. Signup form — must visually convey "curated publication" not "open platform". How does the design signal editorial curation?

## Glossary
| Term | Definition |
|------|-----------|
| Applicant | Unauthenticated user who submitted a signup form; no account yet |
| Contributor | Approved applicant with `role="contributor"` User account |
| Super-admin | Singleton user whose email matches `SUPER_ADMIN_EMAIL` env var |
| Temp password | System-generated one-time password; bcrypt-hashed at rest, expires 72h after issuance |
| Submission | A contributor draft in `status="submitted"` awaiting super-admin review |
| Revision request | Super-admin action returning a submission to `status="revisions_requested"` with plain-text notes |
| Active submission | Any draft in `status="submitted"` or `status="revisions_requested"` |

## Stories in this epic
- [US-001 — Contributor Signup Form](ui/US-001-contributor-signup-form.md) — P0 — Public form for applicants to apply to become contributors
- [US-002 — Signup Application API](backend/US-002-signup-application-api.md) — P0 — Backend endpoint to store applications, enforce rate-limit and cooldown
- [US-003 — Super-admin Signup Queue UI](ui/US-003-superadmin-signup-queue.md) — P0 — Admin view to review applicants and act on each application
- [US-004 — Signup Approve/Reject API](backend/US-004-signup-approve-reject-api.md) — P0 — Backend endpoint to approve or reject applications with cooldown enforcement
- [US-005 — Contributor Account Provisioning & Temp Password](backend/US-005-contributor-account-provisioning.md) — P0 — Provisions contributor account and returns one-time credentials on approval
- [US-006a — First-Login Forced Password Change UI](ui/US-006a-first-login-password-change.md) — P0 — Screen prompting contributor to set their own password on first login
- [US-006b — First-Login Forced Password Change API](backend/US-006b-first-login-password-change-api.md) — P0 — Backend endpoint to validate temp password, accept new password, and clear flag
- [US-007 — Contributor Dashboard](ui/US-007-contributor-dashboard.md) — P0 — Scoped dashboard showing contributor's own drafts, submissions, and revision notes
- [US-008 — Contributor Draft Authoring & Submission UI](ui/US-008-contributor-draft-authoring.md) — P0 — Rich-text editor and submission controls for contributors
- [US-009 — Contributor Article CRUD & Submission API](backend/US-009-contributor-article-crud-api.md) — P0 — Backend endpoints managing draft lifecycle, submit, withdraw, and resubmit
- [US-010 — Super-admin Submission Review Queue UI](ui/US-010-superadmin-submission-review-queue.md) — P0 — Admin view to read submitted drafts and choose approve or request-revisions
- [US-011 — Super-admin Approve/Request-Revisions API](backend/US-011-superadmin-approve-revisions-api.md) — P0 — Backend endpoint to publish an article or return it with notes
- [US-012 — Role-Based Access Enforcement](backend/US-012-role-based-access-enforcement.md) — P0 — Middleware and endpoint guards ensuring no cross-role or cross-contributor data access

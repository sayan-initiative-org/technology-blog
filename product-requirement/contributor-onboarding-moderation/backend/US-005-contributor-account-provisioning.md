---
id: US-005
epic: EPIC-002
title: Contributor account provisioning + temp password
status: draft
priority: P0
estimate: M
created: 2026-05-09
updated: 2026-05-09
depends_on: [US-004]
tags: [contributor, provisioning, auth, temp-password, backend]
---

# Contributor Account Provisioning + Temp Password

## Story
**As a** system
**I want** to create a role="contributor" account with a temp password when an application is approved
**So that** the super-admin can share credentials manually and the contributor can log in

## Context
**Epic:** [Curated Contributor Onboarding & Editorial Moderation](../EPIC.md)
**Journey point:** Immediately after a ContributorApplication is approved via the approve action (US-004); the contributor does not yet have an account and cannot log in until this step completes.
**Why now:** Approval is worthless without account creation. This story is the atomic bridge between a moderated decision and a live credential — nothing downstream (first login, dashboard, draft authoring) can begin until provisioning succeeds. It is on the critical path for P0.

## Acceptance criteria (Given-When-Then)

### Scenario 1: Happy path — account provisioned on approval
- **Given** the approve action on a ContributorApplication succeeds (US-004) and no User record exists for the applicant's email
- **When** provisioning is triggered within the approve request
- **Then** a User record is created with role="contributor", must_change_password=True, temp_password_expires_at set to exactly now + 72 hours (timestamptz), and a bcrypt hash of the generated temp password stored in password_hash
- **And** the plain temp password is returned once in the approve API response body as {"temp_password": "<plain>"} and is never written to any log or stored anywhere else

### Scenario 2: Duplicate email race condition
- **Given** a User record with the same email as the applicant already exists at the moment of User insert (concurrent request or stale state)
- **When** the User insert is attempted
- **Then** the insert is rolled back within the same transaction, ContributorApplication.status is reset to "pending" (unchanged from pre-approve state), and the approve endpoint returns 409 {"code": "email_already_registered"}

### Scenario 3: Super-admin regenerates temp password
- **Given** the super-admin sends POST /api/v1/admin/contributors/{id}/regenerate-password with a valid super-admin token and the {id} matches an existing User with role="contributor"
- **When** the endpoint processes the request
- **Then** a new 16-character temp password is generated, the existing password_hash is overwritten with the new bcrypt hash within a single transaction, temp_password_expires_at is reset to now + 72 hours, must_change_password is set to True, and the plain temp password is returned once in the response body as {"temp_password": "<plain>"}

### Scenario 4: Expired temp password at login (enforcement boundary)
- **Given** a contributor attempts login after their temp_password_expires_at timestamp has passed without having changed their password
- **When** the login endpoint checks the account state
- **Then** login is rejected with 401 {"code": "temp_password_expired"}
- **And** this enforcement is owned by US-006b, not by this story — provisioning sets the expiry field; login reads it

## Behavioral contract

### Provisioning (internal — triggered synchronously by US-004 approve endpoint)

| Output field | Value |
|---|---|
| User.role | "contributor" |
| User.must_change_password | True |
| User.temp_password_expires_at | now + 72h (timestamptz, non-null) |
| User.password_hash | bcrypt hash of the generated 16-char temp password |
| Plain temp password | Returned once in the US-004 approve response body as {"temp_password": "..."} — never logged |

**Side effects:**
- 1 User row inserted
- ContributorApplication.approved_at set before provisioning begins
- If User insert fails: ContributorApplication.status is not changed (whole approve+provision is one transaction)
- Structured log emitted on completion: request_id, application_id, contributor_id (UUID), outcome — temp password value is never included in log output

### Regenerate endpoint: POST /api/v1/admin/contributors/{id}/regenerate-password

**Auth:** super-admin token required (SUPER_ADMIN_EMAIL env var check)

| Dimension | Detail |
|---|---|
| Input | {id} — UUID of the contributor User record (path parameter) |
| Success response | 200 {"temp_password": "<plain>"} |
| Side effects | password_hash overwritten with new bcrypt hash (old hash not readable after commit), temp_password_expires_at reset to now + 72h, must_change_password set to True — all within a single transaction |
| Error — contributor not found | 404 {"code": "contributor_not_found"} |
| Error — user exists but is not a contributor | 409 {"code": "not_a_contributor"} |
| Error — missing or invalid super-admin token | 403 |

**What is never done:**
- Plain temp password is never written to logs
- No email is sent by the system — credential sharing is manual (super-admin to contributor)
- Plain temp password is not stored — only the bcrypt hash is persisted

## Non-functional requirements
- **Performance:** Provisioning (User insert + bcrypt hash) completes in < 500ms p95. bcrypt cost factor is an open question for the architect — it must be set low enough that this ceiling holds while remaining acceptable for security.
- **Rate-limit behavior:** Regenerate endpoint is super-admin only and is not separately rate-limited beyond the existing super-admin auth guard; no OpenRouter calls involved.
- **Accessibility:** Endpoint-only story — no UI. Not applicable.
- **Error handling:** 409 on duplicate email (provisioning race); 404 on contributor not found (regenerate); 409 on wrong role (regenerate); 403 on missing/invalid super-admin token. All error bodies use {"code": "<snake_case_code>"} shape for consistent frontend parsing.
- **Offline / degraded:** If the database is unavailable during provisioning, the approve endpoint returns 503; no partial state is written (transactional).
- **Security:** Temp password is 16-char random alphanumeric generated via secrets.token_urlsafe or equivalent CSPRNG. Plain temp password appears only in the API response body — never in logs, never in the database. Regeneration overwrites the old hash before writing the new one, within a single transaction, so there is no window where both hashes are valid simultaneously. temp_password_expires_at is enforced at login time (US-006b), not at provisioning time. must_change_password and temp_password_expires_at are non-null on all contributor accounts.
- **Data integrity:** Provisioning and ContributorApplication status update are atomic — if the User insert fails for any reason, the application status is not changed. Provisioning is non-idempotent: calling approve twice returns 409 via US-004's own guard, so duplicate account creation cannot occur through the normal flow.
- **Observability:** Structured log on every provisioning attempt: request_id, application_id, contributor_id (UUID on success), outcome (success | email_conflict | db_error). Temp password value is never included in any log line.

## Out of scope for this story
- Sending the temp password by email — no email is sent by the system; credential sharing is a manual super-admin action
- Enforcing temp_password_expires_at at login — owned by US-006b
- Forcing the password change UI — owned by US-006a
- Any contributor dashboard, draft, or article creation — those stories depend on this one but are not part of provisioning
- Public author profile or byline setup — deferred to v2

## Dependencies
- **Stories:** US-004 (approve action) must ship first — provisioning is triggered from the approve endpoint and the plain temp password is returned in that response body
- **Backend prereqs:**
  - User model — requires two new fields: must_change_password (bool, non-null) and temp_password_expires_at (timestamptz, nullable for non-contributor accounts, non-null for contributors)
  - ContributorApplication model — approved_at field must be set before provisioning is called
  - app/core/security.py — bcrypt hash utility and CSPRNG temp password generation (secrets.token_urlsafe or equivalent)
  - SUPER_ADMIN_EMAIL env var loaded via app/core/config.py — gates the regenerate endpoint
- **Frontend prereqs:** None — provisioning is internal; the plain temp password surfaces in the US-004 approve API response, which the admin UI (US-003) must display
- **Data / config:** Migration adding must_change_password and temp_password_expires_at to the users table; architect to decide whether these live on the User model directly or on a separate ContributorProfile table (see open questions)

## Open questions for architect
1. bcrypt cost factor — what value balances security vs the < 500ms p95 provisioning ceiling? The cost factor directly determines bcrypt time; architect should bench on target hardware and set the value before implementation begins.
2. must_change_password + temp_password_expires_at placement — added to the existing User model/table, or a separate ContributorProfile table? Adding to User is simpler but widens the User schema; a ContributorProfile table is cleaner but adds a join. Affects migration scope and the data integrity atomicity guarantee.
3. Provisioning coupling — confirmed sync within the approve request, or deferred (background task)? If sync and bcrypt is slow, the approve endpoint p95 may breach the 300ms ceiling set in US-004's NFRs. Architect to set the ceiling and decide the coupling model before implementation.
4. Regenerate endpoint router placement — lives in the same router as approve/reject (admin_contributors.py) or a separate user-management router?

## Open questions for designer
1. Temp password display in the approve confirmation dialog — should there be a copy-to-clipboard button? Warning copy ("Save this — it won't be shown again")? This affects how the US-003 admin UI surfaces the {"temp_password": "..."} value returned in the approve response.

## Definition of Done
- [ ] All acceptance scenarios pass (automated where practical)
- [ ] NFRs verified (performance < 500ms p95 for provisioning, security constraints on plain password, atomicity on duplicate-email race)
- [ ] Backend tests: happy path + duplicate-email rollback + regenerate success + regenerate not-found + regenerate wrong-role + unauthorized regenerate
- [ ] `/pr-review-backend` passes
- [ ] Plain temp password confirmed absent from all log output (grep check or log-capture test)
- [ ] OpenAPI schema updated for regenerate endpoint; TypeScript types regenerated if frontend consumes it
- [ ] must_change_password and temp_password_expires_at migration applied and reviewed
- [ ] Atomicity verified: simulate User insert failure mid-approve and confirm ContributorApplication.status remains unchanged
- [ ] Persona can receive credentials and log in end-to-end on a fresh environment (with US-006b present)

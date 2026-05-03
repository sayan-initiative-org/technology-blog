# US-006 — Comment Submission and Display

**Epic:** technology-blog-portal
**Priority:** P1
**Persona:** Priya (Practitioner) and Arjun (Follower)

## Story Statement

**As a** reader
**I want** to post a comment on an article using my display name and optional email
**So that** I can share my thoughts and interact with the author

## Context

Anonymous with moderation queue. Display name is required (1–100 characters) and is the only public identifier — it is not an auth identity. Email is optional, stored but never displayed publicly, and is GDPR-scoped personal data. All comments require explicit author approval before appearing publicly. Comment state machine: pending → approved | hidden | deleted. Hidden comments can be re-approved. Deleted comments are irreversible: body replaced with "[comment removed]", display name retained for threading context. One level of threading only: the author can reply to approved comments; replies to replies are not supported.

## Acceptance Criteria

### Scenario 1 — Happy: comment submitted
**Given** a reader fills in display name (required) and comment body (required) with optional email and clicks submit
**When** the form is submitted
**Then** the reader sees the confirmation message "Your comment has been submitted and is awaiting approval" — the comment does NOT appear publicly until the author approves it

### Scenario 2 — Error: display name missing
**Given** a reader submits the comment form with the display name field empty
**When** the form validates
**Then** an inline error "Display name is required" appears adjacent to the field and the form does not submit

### Scenario 3 — Edge: comment too long
**Given** a reader has typed a comment body exceeding 2,000 characters
**When** the form validates on submit
**Then** an inline error "Comment must be under 2,000 characters" appears and the form does not submit; a character count is shown as the reader types to prevent reaching the limit unexpectedly

### Scenario 4 — Happy: approved comment visible
**Given** the author has approved a comment
**When** any reader views the article
**Then** the approved comment is visible with: display name, comment body, and relative post time (e.g. "3 days ago") — email address is never displayed publicly

### Scenario 5 — Happy: author reply visible
**Given** the author has posted a reply to an approved comment
**When** any reader views the article
**Then** the reply appears indented beneath the parent comment, labelled "Sayan (Author)", forming one level of threading — replies to this reply are not possible

## Behavioral Contract

**Inputs:**
- Display name: 1–100 characters, required
- Email: optional; if provided must be valid email format; stored but never displayed publicly
- Comment body: 1–2,000 characters, required
- Article ID

**Outputs:**
- Pending comment stored server-side
- Confirmation message shown to the submitter
- Comment publicly visible only after author approval

**Side effects:**
- Comment stored with state "pending"
- Email stored as GDPR-scoped personal data (never displayed)
- GDPR consent notice shown on the form before the submit button

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Comment submission acknowledged (confirmation message visible) within 1 s |
| Accessibility | WCAG 2.2 AA: form fields have visible labels, error messages linked to inputs via aria-describedby, success confirmation announced via ARIA live region |
| Security | Comment body and display name stored as plain text after HTML and script tags are stripped server-side before storage (stored-XSS prevention) |
| GDPR | Consent notice on the form states that name and optional email are collected, used only for comment display and author communication, and can be requested for deletion. Consent is implicit on submit; the notice must be visible before the submit button. |
| Rate-limit | Max 5 comment submissions per IP per article per 24 hours; excess returns the user-visible message "You've reached the comment limit for today on this article" |
| Data retention | Deleted comment body is replaced with "[comment removed]" in the public view; display name is retained for threading context |

## Out of Scope

- Reader accounts or authentication
- Email notifications to the commenter on approval
- Nested threading beyond 1 level
- Comment voting

## Dependencies

- US-002: comment section is rendered as part of the article page
- US-009: admin moderation panel where author approves, hides, deletes, and replies to comments

## Open Questions

**For architect:** Should author replies be stored as a flag (is_author=true) on the existing comment record, or in a separate replies table? Threading depth is max 1 level.

**For designer:** GDPR consent notice placement — inline above the submit button vs a modal shown on the reader's first comment attempt on any article. Character counter placement relative to the textarea.

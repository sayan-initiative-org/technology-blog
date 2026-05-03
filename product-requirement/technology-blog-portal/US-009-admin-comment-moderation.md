# US-009 — Admin: Comment Moderation

**Epic:** technology-blog-portal
**Priority:** P1
**Persona:** Author (Sayan)

## Story Statement

**As the** author
**I want** to review, approve, hide, delete, and reply to comments from the admin panel
**So that** only appropriate comments appear publicly and I can engage with readers

## Context

All reader-submitted comments start in the "pending" state (submitted via US-006). Comment state machine: pending → approved | hidden | deleted. Hidden comments can be re-approved. Deleted comments are irreversible: the body is replaced with "[comment removed]" and the display name is retained for threading context. Author replies bypass moderation and appear immediately on the public article page. Every status change (approve, hide, delete) is written to an audit log with a timestamp — the log is accessible to the admin only and is not public.

## Acceptance Criteria

### Scenario 1 — Happy: moderation panel loads
**Given** the author opens the comment moderation panel in admin
**When** the panel loads
**Then** pending comments are listed first sorted by submission time ascending (oldest first), followed by approved comments; each entry shows: article title, commenter display name, comment body, submission timestamp, and current status (pending, approved, or hidden)

### Scenario 2 — Happy: comment approved
**Given** the author clicks "Approve" on a pending comment
**When** the action completes
**Then** within 1 s the comment status changes to "approved", the comment becomes publicly visible on the article, and the comment moves out of the pending section in the moderation panel

### Scenario 3 — Happy: comment hidden
**Given** the author clicks "Hide" on an approved comment
**When** the action completes
**Then** the comment is removed from public view, its status changes to "hidden", and it remains in the moderation panel where it can be re-approved

### Scenario 4 — Happy: comment deleted
**Given** the author clicks "Delete" on any comment and confirms the confirmation dialog
**When** the action completes
**Then** the comment body is replaced with "[comment removed]" in the public view, the commenter's display name is retained, and the record is marked as deleted and cannot be recovered

### Scenario 5 — Happy: author reply posted
**Given** the author types a reply to an approved comment and submits it
**When** the reply is saved
**Then** the reply appears immediately on the public article page without requiring moderation, indented beneath the parent comment, and labelled "Sayan (Author)"

### Scenario 6 — Edge: pending comment badge
**Given** 10 or more comments are in the pending state
**When** the author views any page in the admin
**Then** a visible badge showing the pending comment count is displayed in the admin navigation

## Behavioral Contract

**Inputs:**
- Comment ID and action: approve, hide, delete, or reply
- Reply body: 1–2,000 characters (for reply action)

**Outputs:**
- Updated comment status
- Public visibility of the comment updated accordingly
- Reply stored and displayed on the public article page

**Side effects:**
- Delete action replaces the comment body with "[comment removed]" — this is irreversible
- Approve action makes the comment publicly visible immediately
- Every status change (approve, hide, delete) is written to an audit log with a timestamp and the action taken — admin-only access, not public

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Approve, hide, or delete action reflected in admin UI within 1 s; approved comment publicly visible within 3 s |
| Accessibility | WCAG 2.2 AA: action buttons labelled with context (e.g. "Approve comment by Alex"), confirmation dialog for delete is focus-trapped and fully keyboard operable |
| Auth | Moderation panel accessible only to authenticated admin session |
| Audit | Every status change logged with timestamp and action type |

## Out of Scope

- Email notifications to commenters on approval or rejection
- Bulk moderation (selecting and acting on multiple comments at once)
- Automated spam detection (planned future)

## Dependencies

- US-006: comments are submitted by readers and arrive in the pending state
- Admin authentication: assumed to be pre-existing single-user auth; out of scope for this epic

## Open Questions

**For architect:** Should the audit log be stored in the same database table as comments (as additional columns) or in a separate log table?

**For designer:** Moderation panel layout — full list with inline action buttons vs a detail drawer that opens per comment?

# US-005 — Article Reactions

**Epic:** technology-blog-portal
**Priority:** P1
**Persona:** Priya (Practitioner) and Arjun (Follower)

## Story Statement

**As a** reader
**I want** to react to an article with a positive reaction (like, clap, or celebrate)
**So that** I can express how the article made me feel and give the author a signal

## Context

Reactions are session-scoped using a browser session token — no PII stored. Reaction types are like, clap, and celebrate (positive only; dislike was explicitly excluded). One reaction per article per session: changeable and removable by toggling. Session token expires after 30 days of inactivity. The rate-limit of 10 changes per session token per article per hour is enforced silently — no error is surfaced to the reader, which prevents awareness of the limit.

## Acceptance Criteria

### Scenario 1 — Happy: first reaction
**Given** a reader views an article and has not yet reacted in this browser session
**When** the reader clicks one of the three reaction buttons (like, clap, or celebrate)
**Then** the reaction is recorded, that reaction type's count increments visibly by 1, and the selected button shows an active/selected visual state — all within 300 ms of the click

### Scenario 2 — Happy: change reaction
**Given** a reader has already reacted with "clap" in this session
**When** the reader clicks "celebrate"
**Then** the "clap" count decrements by 1, the "celebrate" count increments by 1, and the active visual state moves to the "celebrate" button

### Scenario 3 — Happy: remove reaction (toggle off)
**Given** a reader has already reacted with "like" in this session
**When** the reader clicks "like" again
**Then** the "like" count decrements by 1 and no button shows an active state

### Scenario 4 — Error: reaction request fails
**Given** JavaScript is disabled or the reaction network request fails
**When** a reader clicks a reaction button
**Then** a visible error message "Reaction couldn't be saved, please try again" appears and the displayed count does not change

## Behavioral Contract

**Inputs:**
- Article ID
- Reaction type: like, clap, or celebrate
- Browser session token (anonymous, no PII)

**Outputs:**
- Updated reaction counts for the article
- Active reaction state stored in the browser session

**Side effects:**
- Reaction count persisted server-side
- Session token is anonymous: no name, no email, no IP address stored against it

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Reaction recorded and count updated in UI within 300 ms under normal network conditions |
| Accessibility | WCAG 2.2 AA: each button has an aria-label (e.g. "Clap for this article"), reaction count announced to screen readers, active state communicated via aria-pressed |
| Rate-limit | Max 10 reaction changes per session token per article per hour; excess is silently ignored (no error shown to reader) |
| Privacy | Session token not linked to any PII; expires after 30 days of inactivity |

## Out of Scope

- Dislike reaction
- Reaction analytics dashboard (future)
- Per-user reaction history

## Dependencies

- US-002: reaction bar is rendered as part of the article page
- Session token infrastructure: browser-scoped anonymous token mechanism

## Open Questions

**For architect:** Session token mechanism — browser localStorage UUID vs signed cookie? Must not store PII. Must survive page reload within the same session.

# US-002 — Article Reading Experience

**Epic:** technology-blog-portal
**Priority:** P0
**Persona:** Priya (Practitioner) and Arjun (Follower)

## Story Statement

**As a** reader
**I want** to read an article in a clean, distraction-free layout with related articles surfaced inline
**So that** I can focus on the content and discover connected writing naturally

## Context

Core reading experience. Includes a sticky table-of-contents (desktop sidebar, collapsible on mobile), reading time, quarter label, related articles section at the end (max 3, author-linked), and entry points for the reaction bar and comment section (those are separate stories US-005 and US-006).

## Acceptance Criteria

### Scenario 1 — Happy: full article renders
**Given** a reader navigates to a published article URL
**When** the page loads
**Then** the article body renders in full with: title, author name, publish date, estimated reading time, quarter label (e.g. "Q1 2025"), up to 3 manually linked related articles at the end, and a reaction bar above the comment section

### Scenario 2 — Happy: ToC navigation
**Given** the article contains headings (h2, h3)
**When** the page renders
**Then** a sticky table-of-contents is present (desktop sidebar or mobile collapsible) and clicking a heading anchor scrolls the view to that section

### Scenario 3 — Error: article not found
**Given** a reader navigates to a non-existent article URL
**When** the page loads
**Then** a 404 page is shown with a link back to the home page — no stack trace or server error is exposed to the reader

### Scenario 4 — Edge: no related articles
**Given** the article has no related articles linked by the author
**When** the page renders
**Then** the "Related Articles" section is not rendered — no empty block is shown

## Behavioral Contract

**Inputs:**
- Article slug (URL param)

**Outputs:**
- Rendered article page with metadata, body, ToC, related articles, reaction bar, comment section

**Side effects:** None (read-only render; reactions and comments are separate stories)

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | LCP < 2.5 s on 4G; article body text visible before images load (text-first rendering) |
| Accessibility | WCAG 2.2 AA: body text minimum 16px, line height 1.5 or greater, color contrast ratio 4.5:1 or greater for body text, all images have alt text, article landmark used, reading time announced to screen readers |
| Privacy | No ads, no cookie banners, no pop-ups on the article reading page |

## Out of Scope

- Reactions (US-005)
- Comments (US-006)
- Subscription prompt

## Dependencies

- US-008: article exists and is published
- US-005: reaction bar component rendered on this page
- US-006: comment section component rendered on this page

## Open Questions

**For architect:** Estimated reading time — calculated client-side on word count or stored at publish time?

**For designer:** ToC placement on desktop (left sidebar vs right sidebar vs floating); related articles as inline cards vs footer list

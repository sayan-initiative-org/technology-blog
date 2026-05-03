# US-004 — Quarterly Archive Navigation

**Epic:** technology-blog-portal
**Priority:** P1
**Persona:** Arjun (Follower)

## Story Statement

**As a** Follower reader
**I want** to browse articles grouped by quarter with optional author-written quarter themes
**So that** I can explore Sayan's writing as a series of curated chapters over time

## Context

Quarters are date-based on UTC publish date: Q1 = January–March, Q2 = April–June, Q3 = July–September, Q4 = October–December. The author may optionally set a theme title per quarter in the admin editor (US-008) — for example "Rethinking Observability". Theme titles are shared across all articles published in that quarter. Empty quarters are hidden. Archive lists quarters in reverse chronological order (most recent first).

## Acceptance Criteria

### Scenario 1 — Happy: archive page loads
**Given** a reader navigates to the archive page
**When** the page loads
**Then** all published quarters are listed in reverse chronological order (most recent first); each quarter entry shows: quarter label (e.g. "Q2 2025"), optional theme title if set by the author, article count, and a control to view articles in that quarter

### Scenario 2 — Happy: quarter expanded
**Given** a reader activates the expand control for a quarter
**When** the quarter expands
**Then** all articles published in that quarter are listed with: title, summary excerpt, publish date, reading time — sorted by publish date descending within the quarter

### Scenario 3 — Edge: themed quarter
**Given** the author has set a theme title for a quarter
**When** that quarter renders in the archive
**Then** the theme title appears as a sub-heading beneath the quarter label, visually distinct from the date label

### Scenario 4 — Edge: empty quarter hidden
**Given** a quarter has zero published articles
**When** the archive renders
**Then** that quarter is not shown — empty quarters are hidden entirely

## Behavioral Contract

**Inputs:**
- None (reader-facing read-only view of all published articles)

**Outputs:**
- List of non-empty quarters with article counts, optional theme titles, and expandable article lists

**Side effects:** None

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Archive page LCP < 2.5 s for up to 40 quarters (10 years of data) |
| Accessibility | WCAG 2.2 AA: quarter expand/collapse uses a button element with aria-expanded attribute, keyboard operable, focus managed on expand |
| Quarter assignment | Based on article UTC publish date: Q1 = Jan–Mar, Q2 = Apr–Jun, Q3 = Jul–Sep, Q4 = Oct–Dec |

## Out of Scope

- Series or reading-trail grouping separate from quarterly archive
- Date range filtering

## Dependencies

- US-008: articles have a publish date; quarter theme title is settable in the admin editor

## Open Questions

**For architect:** Quarter theme title storage — separate quarters table/collection or metadata stored on article records?

**For designer:** Accordion expand-in-place vs navigate to a dedicated quarter page?

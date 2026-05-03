# US-001 — Home Page Discovery

**Epic:** technology-blog-portal
**Priority:** P1
**Persona:** Priya (Practitioner) and Arjun (Follower)

## Story Statement

**As a** reader (Practitioner or Follower)
**I want** to arrive at the home page and immediately see what is new, what is popular, and what the author recommends
**So that** I can find something worth reading within 5 seconds without searching

## Context

Entry point for both personas. Layout uses two zones: Follower-zone (Latest Articles + Sayan's Picks) sits above Practitioner-zone (Most Popular). "Most Popular" is defined as highest all-time total reaction count, capped at 5 articles. "Sayan's Picks" is manually curated by the author in admin (US-008). If no picks are set, the section is hidden entirely.

## Acceptance Criteria

### Scenario 1 — Happy: full home page loads
**Given** a reader opens the home page
**When** the page loads successfully
**Then** three distinct sections are visible: "Latest Articles" (up to 5 most recently published articles sorted by publish date descending), "Most Popular" (up to 5 articles with highest all-time total reaction count), and "Sayan's Picks" (up to 5 manually curated articles set by the author in admin)

### Scenario 2 — Edge: mobile viewport
**Given** a reader opens the home page on a mobile device (viewport 480px or less)
**When** the page loads
**Then** all three sections stack vertically, each section heading is visible without scrolling past the fold, and all interactive elements meet WCAG 2.2 AA touch target size (44x44 CSS px minimum)

### Scenario 3 — Edge: zero articles published
**Given** the author has published zero articles
**When** a reader opens the home page
**Then** each section displays a placeholder message such as "No articles yet" — no broken layout, no blank space

### Scenario 4 — Edge: no curated picks set
**Given** the author has not set any "Sayan's Picks" in admin
**When** a reader opens the home page
**Then** the "Sayan's Picks" section is hidden entirely — it does not render as an empty block

## Behavioral Contract

**Inputs:**
- Published article records: title, summary, publish date, reaction count, cover image (optional)
- Curated picks list from admin (may be empty)

**Outputs:**
- Rendered home page with three sections as described above

**Side effects:** None (read-only)

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Page LCP < 2.5 s on a 4G connection |
| Accessibility | WCAG 2.2 AA: all section headings are h2, article cards keyboard-navigable, logical focus order top-to-bottom, touch targets 44x44 CSS px minimum |
| SEO | Page title, meta description, and Open Graph tags present |

## Out of Scope

- Search bar (US-003)
- Email subscription CTA
- Personalisation or algorithmic recommendations

## Dependencies

- US-002: articles exist to link to
- US-008: publish workflow creates articles and sets curated picks

## Open Questions

**For architect:** How is "Most Popular" reaction count maintained — computed on read or denormalised counter updated on each reaction change?

**For designer:** Visual hierarchy between the three sections — same visual weight or Follower-zone (Latest + Picks) visually dominant above Practitioner-zone (Most Popular)?

# US-003 — Search by Title and Summary

**Epic:** technology-blog-portal
**Priority:** P0
**Persona:** Priya (Practitioner)

## Story Statement

**As a** Practitioner reader
**I want** to search articles by title and summary text
**So that** I can find a relevant article about a specific topic without browsing the full archive

## Context

Search runs against title and author-written summary field only — not the full article body. Each article must have an author-written summary (enforced at publish time in US-008). Architect decides the search engine implementation — the requirement is that results are ranked by relevance and returned within the performance NFR. The search implementation must be extensible to semantic/vector search for the future AI layer.

## Acceptance Criteria

### Scenario 1 — Happy: results found
**Given** a reader types a query of 2 or more characters in the search input and submits (Enter key or search button click)
**When** results are returned
**Then** matching articles appear within 1.5 s showing: title, summary excerpt with query terms highlighted, publish date, quarter label — ranked by relevance with title matches ranked above summary matches

### Scenario 2 — Error: no results
**Given** a reader submits a query that matches no articles
**When** results render
**Then** a "No results found for '[query]'" message is shown with a suggestion to browse the quarterly archive — no blank page is shown

### Scenario 3 — Edge: query too short
**Given** a reader submits a query of fewer than 2 characters
**When** the input is validated
**Then** the search does not execute and an inline validation message "Enter at least 2 characters" is shown

### Scenario 4 — Edge: query too long
**Given** a reader submits a query of more than 200 characters
**When** the input is processed server-side
**Then** the query is truncated to 200 characters before execution; no error is thrown to the user

## Behavioral Contract

**Inputs:**
- Search query string: 2 to 200 characters
- Search scope: article title and author-written summary field only (not article body)

**Outputs:**
- Ordered list of matching articles: title, summary excerpt with highlighted terms, publish date, quarter label

**Side effects:** None

## Non-Functional Requirements

| Attribute | Requirement |
|-----------|-------------|
| Performance | Search results returned in < 1.5 s for a corpus up to 500 articles |
| Accessibility | WCAG 2.2 AA: search input has visible label, results list announced via ARIA live region on update, keyboard navigation through results |
| Rate-limit | Max 30 search requests per IP per minute; excess returns HTTP 429 with user-visible message "Too many searches, please wait" |

## Out of Scope

- Full-body semantic search
- Search history
- Saved searches

## Dependencies

- US-008: articles must have author-written summary field populated at publish time

## Open Questions

**For architect:** Search engine choice — PostgreSQL tsvector, SQLite FTS5, or Meilisearch? Must be extensible to semantic/vector search for the future AI layer.

**For designer:** Search bar placement — global nav header vs dedicated search page vs home page hero?

# US-003 — Most Popular Section — Homepage UI

**Epic:** Most Popular Homepage  
**Layer:** Frontend / UI  
**Status:** Draft  
**Date:** 2026-05-24

---

## Story Statement

As a homepage visitor, I want to see a "Most Popular" section mid-page when popular articles exist so that I can quickly find community-validated content.

---

## Context and Codebase Anchors

| Concern | File |
|---------|------|
| Homepage route (query, loading, error, render order) | `frontend/src/routes/HomePage.tsx` |
| Existing `MostPopular` component (stub, needs correction) | `frontend/src/components/home/MostPopular.tsx` |
| Article card component reused by this section | `frontend/src/components/article/ArticleCard.tsx` |
| Sibling section rendered before this one | `frontend/src/components/home/LatestArticles.tsx` |
| Sibling section rendered after this one | `frontend/src/components/home/CuratedPicks.tsx` |
| `HomePageData` type — `most_popular: ArticleCard[]` field | `frontend/src/types/api.ts` (line 76–80) |
| `ArticleCard` interface (id, slug, title, summary, published_at, reaction_count, is_curated_pick, quarter, reading_time_minutes) | `frontend/src/types/api.ts` (line 29–40) |
| Homepage skeleton (inline in route, currently renders 3 generic section blocks) | `frontend/src/routes/HomePage.tsx` (line 9–24) |
| TanStack Query key for homepage data | `frontend/src/lib/queryKeys.ts` — `queryKeys.home()` |

**Observed issues in existing stub** (`MostPopular.tsx`) to address:
1. Renders an empty-state paragraph (`"No articles yet."`) when the array is empty — this violates the requirement that zero DOM nodes appear for the section when the array is empty.
2. Slices to 5 articles (`articles.slice(0, 5)`) — the cap must be 6.
3. Render order in `HomePage.tsx` is incorrect: `MostPopular` is rendered after `CuratedPicks` — it must appear between `LatestArticles` and `CuratedPicks`.

---

## Scenarios — Given / When / Then

### Scenario 1 — Happy path: 1–6 articles returned

**Given** the homepage API responds with `most_popular` containing between 1 and 6 `ArticleCard` objects  
**When** the homepage finishes loading  
**Then** a `<section>` element is present in the DOM  
**And** the section contains an `<h2>` with the visible text "Most Popular"  
**And** every article in the `most_popular` array is rendered as an `ArticleCard`  
**And** no article is filtered out or hidden  
**And** the section appears after the "Latest Articles" section and before the "Sayan's Picks" section in document order

---

### Scenario 2 — Empty array: section absent from DOM

**Given** the homepage API responds with `most_popular: []`  
**When** the homepage finishes loading  
**Then** no element associated with the "Most Popular" section exists in the DOM  
**And** there is no heading, no placeholder text, no empty container, and no element with `display:none` or `visibility:hidden` belonging to this section

---

### Scenario 3 — Edge: exactly 1 article

**Given** the homepage API responds with `most_popular` containing exactly 1 `ArticleCard`  
**When** the homepage finishes loading  
**Then** the section renders with a single `ArticleCard`  
**And** the grid layout does not break — the single card occupies its column without stretching to fill the row or collapsing

---

### Scenario 4 — Loading state: skeleton shown

**Given** the homepage API fetch is in-flight (data not yet resolved)  
**When** the `HomePage` component renders  
**Then** the section area shows a skeleton loader that matches the expected card dimensions (heading placeholder + card placeholders)  
**And** no article content or heading text is visible  
**And** no empty-state message is displayed

---

### Scenario 5 — Edge: exactly 6 articles (maximum)

**Given** the homepage API responds with `most_popular` containing exactly 6 `ArticleCard` objects  
**When** the homepage finishes loading  
**Then** all 6 cards render correctly  
**And** the grid layout is correct at 375 px (mobile), 768 px (tablet), and 1280 px (desktop) breakpoints  
**And** no card is truncated, overlapping, or overflowing its container

---

## Behavioral Contract

| Input | Output |
|-------|--------|
| `most_popular: ArticleCard[]` with length 1–6 | Section rendered: `<h2>` "Most Popular" + N `ArticleCard` instances |
| `most_popular: []` | Nothing rendered — zero DOM nodes for this section |
| Homepage fetch in-flight (`isLoading: true`) | Skeleton placeholder rendered in place of the section |

**Additional rules:**
- All articles received in the array are displayed. No client-side filtering is applied.
- The `reaction_count` field present on `ArticleCard` is not displayed. `ArticleCard` already suppresses it — no change to `ArticleCard` is required.
- The section is not personalised — ordering is determined entirely by the API response.
- Maximum articles rendered: 6. If the API ever returns more than 6, only the first 6 are rendered. (Note: API contract from US-001 caps at 6; the UI guard is a defensive measure only.)

---

## Non-Functional Requirements

### Accessibility (WCAG 2.2 AA)

- The section element must carry `aria-labelledby` pointing to the `<h2>` id, matching the pattern used by `LatestArticles` and `CuratedPicks`.
- The `<h2>` heading text must be "Most Popular" — visible, not sr-only.
- All article cards must be keyboard-navigable in source order.
- The article title link inside `ArticleCard` already handles `focus-visible` styling — no change required there.
- Skeleton elements must carry `aria-hidden="true"` so screen readers do not announce loading placeholders.

### Responsiveness

| Breakpoint | Grid columns |
|------------|-------------|
| < 640 px (mobile, 375 px target) | 1 column |
| 640 px – 1279 px (tablet, 768 px target) | 2 columns |
| ≥ 1280 px (desktop) | 3 columns |

Grid column classes must match the pattern used by `LatestArticles` and `CuratedPicks` (`grid gap-4 sm:grid-cols-2 lg:grid-cols-3`).

### Cumulative Layout Shift (CLS = 0)

- When `most_popular` is empty, the section must produce zero DOM nodes — not a zero-height container — so no space is reserved and then removed.
- The skeleton must occupy the same height and column structure as the populated section to prevent layout shift when data arrives.
- Skeleton card height must match the approximate rendered height of an `ArticleCard` (currently `h-40` per `HomePageSkeleton` in `HomePage.tsx`).

### Skeleton Fidelity

The skeleton for this section must include:
- A heading placeholder (`h-7 w-48 animate-pulse rounded bg-muted mb-6`) matching the heading block used for other sections in `HomePageSkeleton`.
- Card placeholders (`h-40 animate-pulse rounded-lg bg-muted`) in the same grid layout as the populated state.
- The `HomePageSkeleton` component in `HomePage.tsx` currently renders 3 generic section blocks unconditionally. The skeleton must cover the Most Popular section position regardless of whether `most_popular` will ultimately be empty, since the loading state cannot know the final array length.

---

## Dependencies

| Dependency | Detail |
|------------|--------|
| US-001 — backend query | Provides the `most_popular: ArticleCard[]` field on the `/api/homepage` response. No new API contract is needed. |
| `HomePageData` type | Already includes `most_popular: ArticleCard[]` at `frontend/src/types/api.ts` line 77. No type change needed. |
| `ArticleCard` component | `frontend/src/components/article/ArticleCard.tsx` — reused as-is. |
| `queryKeys.home()` | Already defined; homepage data is fetched once and shared across all three home sections. |
| TanStack Query | Data-fetching pattern already in place in `HomePage.tsx`. |

---

## Open Questions for Designer

1. **Card visual treatment:** Should article cards in "Most Popular" use the identical `ArticleCard` component as the main feed, or a visually distinct treatment (e.g. a numbered rank badge, a border accent, or a different card variant) to signal "community-validated"? The current stub reuses `ArticleCard` unchanged. If a distinct variant is needed, a new `PopularArticleCard` component or an `ArticleCard` variant prop will be required — this is the primary unknown that could change implementation scope.

2. **Heading level confirmation:** The section heading is specified as `<h2>`. Confirm this does not conflict with any `<h1>` used on the homepage (e.g. a site tagline or hero heading), which would affect the correct heading hierarchy.

---

## Out of Scope

- Displaying `reaction_count` on cards within this section.
- A "Most Popular" badge on cards in other sections (e.g. the main feed).
- Personalised ordering of the `most_popular` array.
- Author notifications when their article appears in this section.
- Any new API contract or query — existing `queryKeys.home()` and `getHomePage` are reused.

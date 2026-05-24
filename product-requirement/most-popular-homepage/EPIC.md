# Epic: Most Popular Articles Section (Homepage)

**Epic slug:** `most-popular-homepage`

---

## Personas

| Persona | Context |
|---------|---------|
| **Casual visitor** | Landing on the blog for the first time; needs community-validated shortcuts to the best content |
| **Returning reader** | Visits regularly; wants to know what is resonating with the community right now |

Both personas encounter the section mid-scroll on the homepage, after the latest articles section.

---

## User Journey

- **Broader workflow:** Reader lands on homepage → scans latest content → encounters "Most Popular" mid-page → discovers high-signal articles validated by peer reactions → clicks through
- **Just before:** Reader has scrolled past the primary feed, in active discovery mode
- **Just after:** Reader clicks into a high-reaction article they may have otherwise missed
- **Frequency:** Every homepage visit

---

## Problem

All articles on the homepage appear visually equivalent regardless of reaction count. No community-validated signal exists to help readers identify the most valued content. New visitors have no trust anchor; returning visitors cannot see what is resonating.

---

## Outcome & Success Signals

**Outcome:** Homepage visitors discover and click into high-engagement articles they would have otherwise skipped; the section is only visible when it reflects genuine popularity.

**Success signals:**
- Click-through rate on "Most Popular" cards increases vs. equivalent cards in the main feed
- Section appears consistently once the blog has traction (reaction threshold regularly met)
- Admin actively uses threshold/window settings to tune the section

---

## USP Framing

The section earns its place on every visit — disappears entirely when nothing is genuinely popular, making it trustworthy when it does appear. Admin-configurable freshness (rolling time window) keeps it reflecting current community taste.

---

## Scope

### In Scope

- "Most Popular" section on the homepage, mid-page placement (after Latest, before Curated Picks)
- Minimum reaction threshold (default: 5) — section hidden when no article meets it
- Maximum 6 articles, sorted by windowed reaction count (highest to lowest); tiebreak by `published_at DESC`
- Rolling time window for reaction counting (default: 60 days)
- Admin/Super Admin configurable settings: `threshold`, `window_days`, `max_articles` via new `site_config` DB table
- `most_popular: []` signals "hidden" to the frontend — no separate boolean flag

### Out of Scope (Explicit)

- Reaction type weighting (all emoji types count equally)
- Personalised "popular for you" recommendations
- Inline reaction counts visible on section cards
- Badge/label on main feed article cards
- Author notifications when an article enters Most Popular
- Config audit log

---

## Stories

| ID | Title | Domain | File |
|----|-------|--------|------|
| US-001 | Most Popular backend query with threshold + window | Backend | [backend/US-001-most-popular-query.md](backend/US-001-most-popular-query.md) |
| US-002 | Site config store for homepage settings | Backend | [backend/US-002-site-config-store.md](backend/US-002-site-config-store.md) |
| US-003 | Most Popular section — homepage UI | UI | [ui/US-003-most-popular-homepage-section.md](ui/US-003-most-popular-homepage-section.md) |

---

## Traceability

All three stories trace to the epic outcome: visitors discover high-engagement articles; the section is only visible when the popularity threshold is met.

---

## Cross-Cutting NFRs

| Area | Requirement |
|------|-------------|
| Auth | Admin/Super Admin only for config endpoints (US-002) |
| Performance | Backend query < 500ms p95 (US-001); config read < 200ms p95 (US-002) |
| Accessibility | WCAG 2.2 AA for the homepage section (US-003) |
| DOM | Zero DOM nodes when section is empty — no hidden wrappers (US-003) |

---

## Dependencies

- `reactions` table with `created_at` field — confirmed exists
- `articles` table with `status`, `published_at`, `deleted_at` — confirmed exists
- US-002 must be implemented before US-001 (config store must exist first)
- US-001 must be implemented before US-003 can be tested end-to-end

---

## Open Questions

### For Architect

1. **Index strategy** — Is a composite index on `reactions(article_id, created_at)` needed for the windowed `GROUP BY` at scale?
2. **Config read pattern** — Per-request DB read vs. short-lived cache? Choice affects the PATCH side-effect contract in US-002.
3. **`site_config` table design** — Single typed row per domain vs. key-value pairs?

### For Designer

1. **Card treatment** — Should "Most Popular" cards use the same component as the main feed, or a visually distinct treatment to signal community validation?

---

## Glossary

| Term | Definition |
|------|------------|
| **Windowed reaction count** | `COUNT` of reactions with `created_at >= now() - window_days` for a given article |
| **Threshold** | Minimum windowed reaction count an article must have to appear in the section |
| **site_config** | New DB table storing admin-configurable homepage settings |

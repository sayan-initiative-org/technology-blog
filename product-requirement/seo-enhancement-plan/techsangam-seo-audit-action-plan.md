# Techsangam SEO Audit & Action Plan

**Site:** https://techsangam.in
**Stack:** React SPA (client-side rendered) + shadcn/ui + Radix UI + TipTap editor
**Audit date:** July 2026
**Prepared for:** Handoff to developer / SEO implementation

---

## 1. Executive Summary

Techsangam is live with content but has three compounding issues preventing it from being found or shared effectively: a brand-name collision with an unrelated established blog, no confirmed search engine indexing, and a rendering architecture that serves identical generic metadata on every page regardless of content. These need to be fixed **before** any promotion push — driving traffic to a site that can't be found in search or previewed properly on social wastes the effort.

---

## 2. Findings (Priority Order)

### 🚩 P0 — Brand collision with an unrelated, established site
- **techsangam.com** has existed since 2010–2011 (author: Vishy Kuruganti, Bangalore), covering Indian social enterprises and philanthropy — unrelated to this project.
- It has years of accumulated backlinks, an active Twitter/X handle (@TechSangam), and a Facebook page — real domain authority under the exact brand name being used.
- **Risk:** anyone searching "Techsangam" is currently far more likely to land on the wrong site.
- **Fix direction:** always pair "Techsangam" with the personal name ("Sayan Banerjee") in titles, meta tags, and social bios so search engines learn to disambiguate. Longer-term, evaluate whether this name is winnable or whether a name change is worth considering before more SEO equity is invested in it.

### 🚩 P0 — No confirmed search engine indexing
- `site:techsangam.in` returns zero results.
- Exact-phrase search for `"techsangam.in"` returns zero results from the actual site.
- Topic-specific searches (e.g., DPDP/AI governance content matching published articles) return zero results from the site.
- **Fix direction:** submit XML sitemap to Google Search Console, use URL Inspection → Request Indexing on all live posts, verify ownership if not already done.

### 🚩 P0 — Every page serves identical, generic metadata (confirmed, not suspected)
Verified by fetching both the homepage and a specific article
(`/articles/why-indian-startups-copy-instead-of-innovate-and-the-way-out`):

| Field | What's actually served | Should be |
|---|---|---|
| `<title>` | "Technology Blog" (same on every page) | Per-article, keyword-rich, includes brand + name |
| Meta description | Generic site-wide description (same on every page) | Per-article, ~155 chars, summarizes that specific piece |
| Body content in crawled HTML | Empty / not present | Full article text present in initial HTML response |

**Root cause:** plain React SPA (no SSR/SSG framework). Content and meta tags are almost certainly injected client-side after JS execution — crawlers and bots that fetch the raw HTML see an empty shell.

### ⚠️ P1 — Rendering architecture blocks non-JS crawlers entirely
- Google can render JS but does so on a delayed second pass, often incompletely for newer/lower-authority sites.
- Bing, LinkedIn's link-preview bot, WhatsApp/Slack unfurl previews, and most AI search crawlers **do not execute JavaScript at all** — they will always see the generic shell.
- Direct impact: sharing any Techsangam article link on LinkedIn currently shows a generic "Technology Blog" preview card, not the actual headline — actively hurting CTR on the highest-leverage promotion channel.

---

## 3. Technical Fix Plan

### Option A — Prerendering (recommended first step, ship this week)
1. Wire up `react-helmet-async` (or `react-helmet`) so each route sets its own `<title>`, meta description, and Open Graph tags from the article's actual data.
2. Add a build-time prerendering script (Puppeteer or Playwright) that:
   - Loops through every known article slug/route
   - Visits each with a headless browser, waits for React to fully render
   - Saves the rendered HTML to a static file (e.g., `dist/articles/<slug>/index.html`)
3. Configure hosting/deploy so first-load/direct-navigation requests serve the static prerendered HTML, while the JS bundle still hydrates for interactive use.
4. Generate and submit an XML sitemap listing all article URLs.

**Why first:** low effort, ships fast, unblocks indexing and social previews immediately for existing and near-term content.

### Option B — Migrate to Next.js (durable long-term fix)
- shadcn/ui and Radix components are framework-agnostic — this is a routing/data-layer migration, not a UI rewrite.
- App Router gives per-route `generateMetadata()` computed server-side from real article data — no prerender hack needed.
- Server Components render TipTap-authored content (HTML/JSON) directly to real HTML.
- Built-in `sitemap.ts` generation.

**Why later:** real migration effort — treat as a Q3/Q4 project once content cadence and SEO traffic are validated as worth the further investment.

**Recommended sequencing:** Option A now → validate traffic/indexing improves → Option B once justified.

---

## 4. Content SEO Direction (once technical fixes ship)

- Target keyword cluster: "DPDP AI governance," "AI compliance India," "enterprise AI risk management India" — genuinely thin competition from credentialed practitioners right now.
- Add Article schema markup (headline, author, datePublished) to every post once server-rendered.
- Set canonical URLs pointing back to Techsangam on any cross-posted Medium content, so Techsangam gets SEO credit as the original source.
- Add per-article internal links to 2–3 related pieces to build topic clusters.

---

## 5. Priority Checklist

| # | Action | Owner | Priority |
|---|---|---|---|
| 1 | Wire up react-helmet-async for per-route meta tags | Dev | P0 |
| 2 | Build Puppeteer/Playwright prerender script for all article routes | Dev | P0 |
| 3 | Generate + submit XML sitemap to Google Search Console | Dev/Sayan | P0 |
| 4 | Request indexing on all live articles via Search Console | Sayan | P0 |
| 5 | Verify LinkedIn/WhatsApp link preview renders correctly post-fix | Sayan | P1 |
| 6 | Add Article schema markup per post | Dev | P1 |
| 7 | Differentiate brand naming (name + Techsangam) across all metadata/bios | Sayan | P1 |
| 8 | Evaluate Next.js migration scope | Dev | P2 (Q3/Q4) |

---

*This document consolidates a live SEO audit conducted via direct site fetch and search verification. Re-verify indexing status 2–3 weeks after fixes ship.*

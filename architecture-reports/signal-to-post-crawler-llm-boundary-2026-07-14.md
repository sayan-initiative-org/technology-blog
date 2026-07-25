# Signal-to-Post Research Engine — Crawler/LLM Boundary & Persistence
**Date:** 2026-07-14
**Mode:** Full Feasibility
**Verdict:** GO

## Decision
Where the crawler↔LLM boundary sits across the 4-stage research pipeline, how the "angle-taken" signal is computed, which discovery sources ship in MVP, and the persistence layer.

## Constraints in play
- Solo user, near-daily use. Read-light, write-light workload.
- OpenRouter free tier (~20 req/min; 429s are routine, not edge cases).
- Once-daily scheduled scan + on-demand re-run. **No real-time monitoring.**
- Keep per-run LLM round-trips lean (free-tier budget).
- Small team, modest deploy target (single host / Fly / Render / Railway).
- User decisions locked in this session: **crawler (not LLM) for topic discovery**; **Postgres** for persistence (preference/familiarity).

## Pipeline boundary (final)

| Stage | Engine | Rationale | Layers |
|---|---|---|---|
| **US-001 Wave Scan** | **Crawler** — deterministic ingestion + scoring | Counting coverage & freshness is math, not generation. Reproducible, cost-free, no rate-limit exposure. | Router → Service → DAO |
| **US-002 Angle Finder** (+ angle-taken) | **LLM** (OpenRouter + fallback chain) | Generating a "take" and judging whether the user's take already exists is semantic. | Router → Service (LLM client) → DAO |
| **US-003 Sourced Brief** | **LLM** + fetched sources | Synthesis over crawled facts; vendor pricing (AWS/Azure/GCP) required as FinOps grounding. | Router → Service → DAO |
| **US-004 One-Brief-Three-Posts** | **LLM** | Generative drafting per platform. | Router → Service → DAO |

**US-001 makes zero LLM calls.** All LLM exposure (and rate-limit NFRs) lives in US-002→004.

## Resolved open questions

### 1. Crawler / ingestion approach
- **Sources (MVP):** RSS/Atom feeds (tech news + newsletters) + arXiv API. **Social chatter deferred** — LinkedIn/X are paid/ToS-fragile on free-tier; HN/Reddit can be added later as a free proxy.
- **Feed registry:** a `feeds` table; user manages the source list (add/remove/enable).
- **Scoring:** deterministic `freshness × volume × niche-fit`. Freshness from publish timestamps; volume from cross-feed coverage count; niche-fit from keyword/topic match to the user's FinOps/AI taxonomy.
- **Cadence:** one scheduled job (daily) + an on-demand re-run endpoint. No real-time.

### 2. "Angle-taken" signal → **deferred to US-002**
US-001 reports **topic-volume only** (deterministic). The LLM in the Angle Finder — which already reads the topic's coverage to generate takes — flags whether the user's contrarian take already exists. Keeps US-001 LLM-free with no rate-limit NFR on the scan.

### 3. Crawler↔LLM boundary & call ceiling
Boundary is the US-001/US-002 line above. Per-run LLM ceiling stays lean: generative stages only, with a per-user token bucket at the FastAPI layer separate from OpenRouter's limit; on 429, fall through the model chain before failing.

### 4. Persistence → **Postgres via SQLAlchemy async**
- Tables: `feeds` (registry), `scan_runs` (daily run history), `topics` (scored discovery output), `voice_profile` (US-007 tone/niche/preferences).
- **DB-agnostic access layer (async SQLAlchemy)** so a fallback to SQLite is a config change, not a rewrite — chosen because Postgres here is preference, not a concurrency/pgvector requirement.

## Options considered (persistence)

### Option A: SQLite (aiosqlite)
- Shape: single-file DB, zero ops, async via SQLAlchemy.
- Pros: no infra, perfect for solo read-light/write-light.
- Cons: weak on concurrent writes; no managed backups.
- Fits constraints: yes — but user prefers Postgres.

### Option B: Postgres (SQLAlchemy async) — **chosen**
- Shape: managed or containerized Postgres.
- Pros: team familiarity; clean upgrade path to pgvector/concurrency later.
- Cons: an ops surface SQLite doesn't have; minor overkill for solo scale.
- Fits constraints: yes, given DB-agnostic access layer preserves reversibility.

## Recommendation
Ship the crawler/LLM boundary as tabled: **US-001 deterministic crawler (RSS + arXiv, social deferred), angle-taken deferred to US-002, generative stages on OpenRouter with 429 fallback, Postgres via async SQLAlchemy behind a DB-agnostic DAO.** This honors the user's crawler + Postgres calls while keeping discovery cost-free and the whole thing reversible to SQLite.

## What would change this
- If concurrent multi-worker scans appear → Postgres becomes a hard requirement (not just preference).
- If semantic search over past briefs is wanted → add pgvector (already de-risked by choosing Postgres).
- If social-chatter crowdedness proves essential to the "angle-taken" quality → add HN/Reddit free APIs to US-001, or a light LLM classify pass (reintroduces a scan rate-limit NFR).

## Next step
Return to `/business-analyst` to finalize **US-001**'s behavioral contract + NFRs: deterministic scan (no LLM/rate-limit NFR; add a fetch-failure/stale-feed NFR instead), topic-volume scoring, `feeds`/`scan_runs`/`topics` persistence, once-daily + on-demand cadence.

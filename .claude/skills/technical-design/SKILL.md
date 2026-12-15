---
name: technical-design
description: How to write a tech spec and ADRs for this repo and break work into mergeable sub-issues. Use when designing a feature after PRD approval, documenting an architecture decision, or planning implementation tasks.
---
# Technical design

Files: `tech-spec-template.md` → `docs/design/<issue>-<slug>.md`; `adr-template.md` → `docs/adr/NNNN-<title>.md`
(NNNN = next number in `docs/adr/`).

## Principles
- Fit the existing architecture (Next.js App Router → generated client → FastAPI routes → services → repositories → Postgres).
  Deviations need an ADR.
- **Contract first**: define API schemas before code; the OpenAPI spec generates the web client.
- **Every AC maps to a component and a test level** (traceability table in the spec).
- **Design for rollback**: feature flag for user-visible changes, expand/contract migrations, no destructive
  migration in the same release as the code that stops using a column.
- **Observability is part of the design**: log events, metrics, alerts and dashboards for each new path.
- Quantify against NFRs (expected RPS, payload sizes, query plans for new queries and the index that backs them).

## Write an ADR when
A choice is hard to reverse, adds a dependency/service, changes a cross-cutting pattern, or picks between real
alternatives. Status flow: Proposed → Accepted (with `approved:design`) → Superseded by NNNN.

## Task breakdown rules
- Vertical and independently mergeable behind the flag; ≤ 1 day each; each lists its ACs.
- Order: API contract → migration (expand) → backend → `make client` → frontend → e2e → cleanup (contract).
- Create as sub-issues labelled `type:task` with `Parent: #<issue>` in the body.

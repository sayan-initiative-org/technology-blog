---
name: prd-writing
description: How to write a product requirements document (PRD) for this repo - structure, testable acceptance criteria with AC-n IDs, NFRs with numbers, metrics, scope and open questions. Use when gathering requirements, writing or reviewing a PRD, or refining a feature request issue.
---
# PRD writing

Use `template.md` in this folder. Save as `docs/prd/<issue>-<slug>.md`.

## Rules that make a PRD buildable
1. **Problem before solution.** Who hurts, how often, what it costs today (evidence: tickets, data, quotes).
2. **Acceptance criteria are tests.** Given/When/Then, observable from outside the system, one behavior each,
   numbered globally `AC-1…AC-n`. Bad: "fast and easy". Good: "AC-4 Given 10k items, When I search, Then results render ≤ 800 ms p95".
3. **Every story has at least one unhappy-path AC** (invalid input, no permission, empty state, failure of a dependency).
4. **NFRs carry numbers**: performance (p95), scale (rows/RPS), availability, security/privacy class of data,
   accessibility (WCAG 2.2 AA), browsers/devices, i18n.
5. **Scope is explicit**: In / Out / Later. Out-of-scope is as important as in-scope.
6. **Metrics**: one primary success metric with target and time window, guardrail metrics, and event names to emit.
7. **Open questions** have an owner and a due date. A PRD with blocking open questions is not ready for approval.
8. **No implementation** (no tables, endpoints, frameworks) — that belongs in the tech spec.

## Readiness check (before asking for `approved:prd`)
- [ ] Problem, users, outcome clear in ≤ 3 sentences
- [ ] Every story has ≥ 1 happy and ≥ 1 unhappy AC
- [ ] NFRs quantified
- [ ] UI: yes/no set (decides whether /prototype runs)
- [ ] No blocking open questions

---
description: Phase 8 – Delivery. Confirm the feature is live in prod, update docs, report to stakeholders, capture lessons learned and close the issue
argument-hint: "<issue number>"
---
# /deliver — close the loop

Issue: #$ARGUMENTS

## Gate check
The prod deployment containing this issue's PRs was verified GO (look for the `/deploy-verify prod` comment). Otherwise STOP.

## Steps
1. Delegate to **docs-writer**: update PRD and tech spec status (Shipped / Implemented, "Changes during build"), user
   docs, runbooks and configuration docs; propose ≤ 3 lessons-learned rules.
2. Delete the prototype folder `apps/web/src/app/(prototypes)/proto/$ARGUMENTS-*` if it still exists.
3. Remove the feature flag plan: if the flag is ON in prod and stable, create a follow-up `type:task` issue
   "Remove flag ff_<name>" (contract step), plus any contract-migration follow-ups from the tech spec.
4. Post a delivery summary on the issue: what shipped (version, date), how to use it, metrics to watch (from the PRD) with
   where to see them, follow-up issues.
5. Show me the proposed lessons-learned rules; after I confirm, add them to the "Lessons learned" section of `CLAUDE.md`.
6. Commit docs on `docs/$ARGUMENTS-delivery`, open PR. Label `phase:delivered`.

## 🛑 Human gate
Tell me: "Merge the docs PR and close #$ARGUMENTS. Schedule a metrics check in 2 weeks against the PRD targets."

---
name: release-management
description: Release process for this repo - Conventional Commits, semantic versioning, changelog, release notes, readiness checklist, GitHub release that triggers staging and prod deploys, and hotfixes. Use when preparing, reviewing or troubleshooting a release.
---
# Release management

## Versioning
Semantic versioning from Conventional Commits since the last tag:
`feat!:` / `BREAKING CHANGE:` → MAJOR · `feat:` → MINOR · `fix:`/`perf:`/others → PATCH.

## Readiness checklist (all ✅ before drafting the release)
- [ ] main CI green on the release commit; dev deployment verified (devops-engineer GO)
- [ ] Every included issue: `approved:prd`, `approved:design`, PR approved by a human, test report all ✅
- [ ] Migrations backward compatible; destructive steps listed explicitly
- [ ] Unfinished features behind flags, default OFF in prod values
- [ ] Security review PASS for the release diff; no HIGH/CRITICAL dependency findings
- [ ] Release notes written (template), rollback steps written

## Steps
1. release-manager → `release/vX.Y.Z` PR with `CHANGELOG.md` + `docs/releases/vX.Y.Z.md`.
2. Human merges → human publishes the GitHub release `vX.Y.Z` (agent only prepares the command).
3. `cd.yml` deploys staging (approval) → smoke → prod (approval) → smoke.
4. devops-engineer verifies each environment; `/deliver` closes the loop.

## Hotfix
Branch `fix/<issue>-<slug>` from the release tag → PR to main (fast-tracked review, still human-approved) →
patch release `vX.Y.(Z+1)`. Never patch prod by hand.

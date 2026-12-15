---
description: Phase 6 – Release. Release-manager checks readiness, writes changelog and release notes, opens the release PR and prepares the GitHub release
argument-hint: "[version override, e.g. 1.4.0]"
---
# /release — prepare a release

Version override: $ARGUMENTS

1. Delegate to **release-manager**: "Prepare the next release (override: '$ARGUMENTS') following the release-management skill.
   Return the version, readiness checklist and included issues."
2. In parallel, ask **security-auditor** to review `git diff <last-tag>..origin/main` and run the dependency audit.
3. Every included feature issue must have `approved:qa`. List any that don't and ask whether to exclude them (via flag OFF) or wait.
4. Show me the readiness checklist. Any ❌ → STOP and explain what's needed.
5. If all ✅: release-manager opens the `release/v<x.y.z>` PR with CHANGELOG + `docs/releases/v<x.y.z>.md`.
6. Label included issues `phase:release`.

## 🛑 Human gate
Stop. Tell me: "1) Review and merge the release PR. 2) Run (or let me run, with your approval):
`gh release create v<x.y.z> --title v<x.y.z> --notes-file docs/releases/v<x.y.z>.md` — publishing triggers the CD
pipeline. 3) Approve the `staging` deployment in GitHub Actions. Then run `/deploy-verify staging v<x.y.z>`."

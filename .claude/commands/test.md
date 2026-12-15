---
description: Phase 5 – Verification. Test-engineer runs the full QA pass against all acceptance criteria on main / dev and writes the test report
argument-hint: "<issue number>"
---
# /test — QA and acceptance

Issue: #$ARGUMENTS

## Gate check
All task sub-issues of #$ARGUMENTS are closed (`gh issue list --search "Parent: #$ARGUMENTS" --state open`). If not,
list the open ones and STOP.

## Steps
1. `git switch main && git pull`.
2. Delegate to **test-engineer**: "Full QA for #$ARGUMENTS: build the AC→test traceability matrix from the PRD, fill gaps,
   run `make test` and `make e2e` (new e2e specs 3× for flakiness), check NFRs we can measure locally (p95 timings
   from e2e traces, a11y via Playwright `axe` if configured). Write `docs/design/$ARGUMENTS-<slug>-test-report.md`."
3. If dev is deployed with this code, ask **devops-engineer** to verify the dev deployment and run smoke checks.
4. Product bugs found → create bug issues (`type:bug`, `Parent: #$ARGUMENTS`) with reproduction steps; do not fix here.
5. Commit any new tests + report on `test/$ARGUMENTS-qa`, open PR "QA: <feature>".
6. `gh issue edit $ARGUMENTS --remove-label phase:build --add-label phase:test` and comment the matrix summary.

## 🛑 Human gate
Stop. Show the matrix (AC → ✅/❌). Tell me: "If all ACs pass, merge the QA PR, do a quick exploratory check on dev, and
add `approved:qa` to #$ARGUMENTS. Next: `/release`. If bugs were filed, fix them with `/implement $ARGUMENTS <bug>`."

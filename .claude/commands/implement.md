---
description: Phase 4 – Implementation. Orchestrates backend, frontend and test agents task by task (TDD), then reviews and opens a draft PR
argument-hint: "<issue number> [task sub-issue number]"
---
# /implement — build it

Arguments: $ARGUMENTS (first = parent issue; optional second = a single task sub-issue to do)

## Gate check
Parent issue must have `approved:design`. Otherwise STOP.

## Steps
1. Read the tech spec `docs/design/<issue>-*.md` and the task list (`gh issue list --search "Parent: #<issue>" --label type:task`).
   Pick the task given, or the first open task whose dependencies are done. Show me the plan for this task in ≤ 8 lines.
2. `git switch main && git pull && git switch -c feat/<issue>-<slug>` (or reuse the existing feature branch).
3. Delegate by layer, in the spec's order:
   - API/DB work → **backend-engineer** (contract → migration → service → route → tests; then `make client` if the contract changed)
   - UI work → **frontend-engineer** (uses the generated client; promotes prototype screens properly)
   - Run independent backend and frontend tasks in parallel only when the contract is already merged/generated.
4. After each task: run `make verify`. On failure, send the failing output back to the responsible agent (max 3 loops,
   then stop and ask me).
5. Quality pass on the whole branch, in parallel:
   - **test-engineer**: traceability matrix + missing tests + e2e for completed stories
   - **code-reviewer**: review `git diff origin/main...HEAD`
   - **security-auditor**: review the same diff
   Fix every MUST and every HIGH/CRITICAL finding via the right engineer agent, then re-run `make verify`.
6. Commit (Conventional Commits), push (I approve), open/refresh a **draft** PR:
   `gh pr create --draft --title "feat: <feature> (#<issue>)" --body-file <tmp>` using `.github/pull_request_template.md`,
   with the AC coverage table, review verdicts and test results filled in. Body must contain `Closes #<task>`.
7. Close the loop on the task issue (comment PR link) and set the parent label `phase:build`.

## 🛑 Human gate
Stop. Summarize: tasks done/remaining, PR link, open risks. Tell me: "Review the PR. When CI is green, mark it Ready
for review and approve/merge it yourself. Next task: `/implement <issue>`; when all tasks are merged: `/test <issue>`."

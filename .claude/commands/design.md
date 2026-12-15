---
description: Phase 3 – Technical design. Solution-architect writes tech spec, API contract, ADRs and creates task sub-issues
argument-hint: "<issue number>"
---
# /design — technical design and plan

Issue: #$ARGUMENTS

## Gate check
Labels must include `approved:prd`, and `approved:prototype` unless the issue has `ui:no`. Otherwise STOP and say which
approval is missing.

## Steps
1. Delegate to **solution-architect**: "Design #$ARGUMENTS following the technical-design, api-contract and db-migrations
   skills. Inputs: the PRD, the prototype README and the codebase. Write the tech spec and ADRs, but DO NOT create
   sub-issues yet — return the proposed task list."
2. In parallel, ask **security-auditor** to review the tech spec draft for threats (authz, data exposure, abuse).
3. Present: design summary, ADRs, security notes, and the task list. Ask me to confirm or adjust the tasks.
4. After my confirmation, have solution-architect create the sub-issues (`type:task`, `Parent: #$ARGUMENTS`).
5. Branch `docs/$ARGUMENTS-design`, commit `docs(design): <feature> (#$ARGUMENTS)`, push, open PR "Design: <feature>".
6. `gh issue edit $ARGUMENTS --remove-label phase:prototype --remove-label phase:requirements --add-label phase:design`.

## 🛑 Human gate
Stop. Tell me: "Review and merge the design PR, then add `approved:design` to #$ARGUMENTS. Next: `/implement $ARGUMENTS`."

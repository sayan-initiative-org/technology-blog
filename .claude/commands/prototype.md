---
description: Phase 2 – Prototyping. Ux-prototyper builds a clickable Next.js prototype with mock data and opens a preview PR
argument-hint: "<issue number>"
---
# /prototype — clickable prototype

Issue: #$ARGUMENTS

## Gate check
Run `gh issue view $ARGUMENTS --json labels --jq '[.labels[].name]'`.
- Missing `approved:prd` → STOP and tell me the PRD must be approved first.
- Has `ui:no` → tell me prototyping is skipped and suggest `/design $ARGUMENTS`.

## Steps
1. Delegate to **ux-prototyper**: "Build the prototype for #$ARGUMENTS from `docs/prd/$ARGUMENTS-*.md` following the
   prototype-nextjs skill. First list screens/states, then build, verify with Playwright MCP, and return routes + AC coverage."
2. Show me the screen list and AC coverage. Ask if anything is missing before the PR.
3. Branch `proto/$ARGUMENTS-<slug>`, commit `feat(proto): <feature> prototype (#$ARGUMENTS)`, push, open the PR with label
   `preview` (the preview workflow comments the URL).
4. `gh issue edit $ARGUMENTS --remove-label phase:requirements --add-label phase:prototype` and comment the PR link.

## 🛑 Human gate
Stop. Tell me: "Share the preview URL with stakeholders. Iterate with `/prototype $ARGUMENTS` + feedback, or comment
`@claude` on the PR. When satisfied, add `approved:prototype` to #$ARGUMENTS (the PR can be closed, not merged).
Next: `/design $ARGUMENTS`."

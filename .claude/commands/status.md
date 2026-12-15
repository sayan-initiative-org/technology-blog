---
description: Show where an issue is in the SDLC, which human approvals exist, what's blocking, and the next command to run
argument-hint: "<issue number>"
---
# /status

Issue: #$ARGUMENTS

Gather (read-only):
- `gh issue view $ARGUMENTS --json title,state,labels,comments`
- Sub-issues: `gh issue list --search "Parent: #$ARGUMENTS" --state all --json number,title,state`
- PRs: `gh pr list --search "$ARGUMENTS" --state all --json number,title,state,isDraft,reviewDecision,statusCheckRollup`
- Docs present: `docs/prd/$ARGUMENTS-*`, `docs/design/$ARGUMENTS-*`, test report

Print exactly:
```
#<n> <title>
Phase: <phase:* label>
Gates:  PRD [✅/⬜]  Prototype [✅/⬜/skip]  Design [✅/⬜]  QA [✅/⬜]
Tasks:  <closed>/<total>   PRs: <list with state + CI>
Blocking: <what is missing, who must act>
Next:   <the single command or human action>
```

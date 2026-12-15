---
description: Phase 1 – Requirements. Product-analyst writes the PRD with AC-n acceptance criteria and opens a docs PR for approval
argument-hint: "<issue number>"
---
# /prd — requirements gathering

Issue: #$ARGUMENTS

1. Read the issue and comments: `gh issue view $ARGUMENTS --comments`.
2. Delegate to the **product-analyst** subagent: "Write the PRD for issue #$ARGUMENTS following the prd-writing skill.
   Return the path, AC list and open questions."
3. Show me the open questions. If any are blocking, ask me now and have product-analyst update the PRD with my answers.
4. Create branch `docs/$ARGUMENTS-prd`, commit `docs(prd): <feature> (#$ARGUMENTS)`, push (I'll approve the push), and
   `gh pr create --title "PRD: <feature> (#$ARGUMENTS)" --body "Refs #$ARGUMENTS" --label "type:docs"`.
5. Update labels: `gh issue edit $ARGUMENTS --remove-label phase:intake --add-label phase:requirements`.
6. Comment on the issue with the PRD summary and PR link.

## 🛑 Human gate
Stop here. Tell me: "Review and merge the PRD PR, then add the label `approved:prd` to #$ARGUMENTS.
Next: `/prototype $ARGUMENTS` (UI) or `/design $ARGUMENTS` (no UI)."

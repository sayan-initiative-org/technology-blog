---
description: Phase 0 – Turn a raw idea into a well-formed GitHub feature issue (or refine an existing one)
argument-hint: "<idea text> | <issue number>"
---
# /intake — capture the request

Input: $ARGUMENTS

1. If the input is a number, read it: `gh issue view <n> --comments`. Otherwise treat it as a new idea.
2. Search for duplicates: `gh issue list --search "<key words>" --state all --limit 10`. If a likely duplicate
   exists, show it and ask whether to continue.
3. Ask me (in ONE message, max 5 questions) only what is needed to fill the feature template:
   problem & who has it, desired outcome, evidence/urgency, constraints/deadline, UI involved?
4. Create or update the issue using the structure of `.github/ISSUE_TEMPLATE/feature.yml`:
   - new: `gh issue create --title "<concise outcome-oriented title>" --body-file <tmp> --label "type:feature,phase:intake"`
   - add `ui:no` if no user interface is involved (skips /prototype).
5. Add the issue to the GitHub Project if one is configured (`gh project item-add` — ask for the project number once).
6. Report: issue link, labels, and next step: `/prd <n>`.

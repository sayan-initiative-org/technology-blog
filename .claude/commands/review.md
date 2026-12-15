---
description: Review a PR (or the current branch) with code-reviewer and security-auditor in parallel and post a consolidated review comment
argument-hint: "[PR number]"
---
# /review — independent review

Target: ${ARGUMENTS:-current branch}

1. Get the diff: `gh pr diff $ARGUMENTS` (or `git diff origin/main...HEAD` when no PR number is given). Also read the linked
   issue's ACs and the tech spec.
2. Run **code-reviewer** and **security-auditor** in parallel on that diff.
3. Consolidate into one report: verdict, MUST items, security findings by severity, AC coverage, SHOULD/NIT (collapsed).
4. If a PR number was given, post it: `gh pr comment $ARGUMENTS --body-file <tmp>`. Do not approve or request changes
   formally — that is the human reviewer's decision.
5. Offer: "Want me to fix the MUST items now?" (fixes go through backend-engineer / frontend-engineer).

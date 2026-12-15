#!/usr/bin/env bash
# SessionStart: give Claude a short snapshot of where work stands. Output is added to context.
cd "${CLAUDE_PROJECT_DIR:-$PWD}" || exit 0
branch="$(git branch --show-current 2>/dev/null || echo '?')"
echo "## Session snapshot"
echo "- Branch: ${branch}"
issue="$(printf '%s' "$branch" | sed -nE 's#^(feat|fix|docs|proto)/([0-9]+)-.*#\2#p')"
if [ -n "$issue" ] && command -v gh >/dev/null 2>&1; then
  gh issue view "$issue" --json number,title,labels \
    --jq '"- Issue #\(.number): \(.title)\n- Labels: \([.labels[].name] | join(", "))"' 2>/dev/null || true
fi
echo "- Uncommitted files: $(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')"
echo "- Reminder: approved:* labels are human-only. Use /status <issue> to see the next phase."
exit 0

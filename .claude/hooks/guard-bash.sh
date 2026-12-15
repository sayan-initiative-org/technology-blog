#!/usr/bin/env bash
# PreToolUse(Bash): block commands that bypass the human gates or are destructive.
# Exit 2 = block the tool call; stderr is shown to Claude so it can change course.
set -euo pipefail

input="$(cat)"
cmd="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("command",""))')"

block() { echo "BLOCKED by guard-bash: $1" >&2; exit 2; }

# 1. Human gates: agents may never set or clear approved:* labels.
if printf '%s' "$cmd" | grep -Eq -- '--(add|remove)-label[= ]+["'"'"']?[^ ]*approved:'; then
  block "approved:* labels are human-only gates. Ask the human to review and apply the label."
fi
if printf '%s' "$cmd" | grep -Eq 'gh api .*labels' && printf '%s' "$cmd" | grep -q 'approved:'; then
  block "approved:* labels are human-only gates (gh api route)."
fi

# 2. Never merge, push to main, or force anything.
printf '%s' "$cmd" | grep -Eq 'gh pr merge'                                  && block "humans merge PRs."
printf '%s' "$cmd" | grep -Eq 'git push.*(--force|-f( |$)|--force-with-lease)' && block "no force pushes."
printf '%s' "$cmd" | grep -Eq 'git push[^|;&]*[ :](main|master)( |$)'          && block "never push to main; open a PR."

# 3. Production is deployed only by the CD pipeline after human approval.
if printf '%s' "$cmd" | grep -Eq '(helm (upgrade|install|rollback)|kubectl (apply|delete|scale|rollout undo))' \
   && printf '%s' "$cmd" | grep -Eq '(prod|production)'; then
  block "production changes go through the CD workflow with environment approval."
fi

# 4. Destructive / secret-leaking commands.
printf '%s' "$cmd" | grep -Eq 'rm -rf (/|~|\$HOME|\.|\*)( |$)'          && block "destructive rm."
printf '%s' "$cmd" | grep -Eq '(cat|less|head|tail|printenv|env)( .*)? .*\.env' && block "do not read .env files."
printf '%s' "$cmd" | grep -Eq 'alembic downgrade'                        && block "downgrades need a human; write a new forward migration."
printf '%s' "$cmd" | grep -Eq '(DROP (TABLE|DATABASE)|TRUNCATE )'       && block "destructive SQL needs a human."

exit 0

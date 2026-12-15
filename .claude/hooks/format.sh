#!/usr/bin/env bash
# PostToolUse(Edit|MultiEdit|Write): auto-format the file Claude just changed. Never blocks.
input="$(cat)"
path="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)"
[ -z "$path" ] || [ ! -f "$path" ] && exit 0
root="${CLAUDE_PROJECT_DIR:-$PWD}"

case "$path" in
  *.py)
    (cd "$root/apps/api" && uv run ruff format "$path" >/dev/null 2>&1 && uv run ruff check --fix "$path" >/dev/null 2>&1) || true ;;
  *.ts|*.tsx|*.js|*.jsx|*.json|*.css|*.md|*.yml|*.yaml)
    (cd "$root" && npx --no-install prettier --write "$path" >/dev/null 2>&1) || true ;;
esac
exit 0

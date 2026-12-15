#!/usr/bin/env bash
# PreToolUse(Edit|MultiEdit|Write): protect files agents must not touch.
set -euo pipefail

input="$(cat)"
path="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))')"
[ -z "$path" ] && exit 0
rel="${path#"${CLAUDE_PROJECT_DIR:-$PWD}"/}"

block() { echo "BLOCKED by guard-files: $1 ($rel)" >&2; exit 2; }

case "$rel" in
  .env|.env.*|*/.env|*/.env.*|*.pem|*.key|*/secrets/*)
    block "secrets/env files are off-limits" ;;
  packages/api-client/src/generated/*)
    block "generated client — change the API and run 'make client' instead" ;;
  pnpm-lock.yaml|*/uv.lock|uv.lock)
    block "lockfiles change only via 'pnpm add' / 'uv add'" ;;
  .claude/hooks/*|.claude/settings.json|.github/workflows/gate-guard.yml|.github/CODEOWNERS)
    block "guardrail files are changed by humans only" ;;
esac

# Existing Alembic migrations are immutable; new files are fine.
if [[ "$rel" == apps/api/alembic/versions/*.py && -f "$path" ]]; then
  block "never edit an applied migration; create a new one with 'make migration m=...'"
fi

exit 0

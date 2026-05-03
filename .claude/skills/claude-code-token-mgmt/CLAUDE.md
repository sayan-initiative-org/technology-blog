# Token Management Module

This module provides token estimation, optimization, and budget planning
capabilities for Claude Code sessions. Import it into your project's CLAUDE.md
or drop the entire directory into your codebase.

## How to use

Add this line to your root `CLAUDE.md` to load this module:

```
@claude-code-token-mgmt/CLAUDE.md
```

Or copy the relevant sections directly into your existing CLAUDE.md.

---

## Token estimation rules

When working in this codebase, apply these estimation rules before large
operations to avoid context overflow:

**Estimation formula:**
- Prose / markdown: `character_count / 4` ≈ token count
- Code / JSON / YAML: `character_count / 3.5` ≈ token count
- Mixed files: split by section type and sum

**Thresholds:**
- Under 400 tokens per turn → low overhead, proceed normally
- 400–800 tokens → medium; avoid reading unnecessary files
- 800–1500 tokens → high; use targeted references only
- Over 1500 tokens → critical; run `/compact` before continuing

---

## File reading discipline

Apply these rules when deciding which files to read:

1. Read only files directly relevant to the current task
2. Prefer reading specific line ranges over entire files
   - Good: "read agents/user_story_agent.py lines 45–92"
   - Avoid: "read everything in the agents/ directory"
3. Do not pre-load documentation or reference files at session start
   - Load them at the point of need
4. For large files (>300 lines), read the function signature or class header
   first, then load specific methods only when needed

---

## Session management rules

1. Run `/compact` proactively every 20–30 turns, not reactively when slow
2. Start a new session for each discrete task; do not carry debugging context
   into feature implementation sessions
3. After `/compact`, verify the summary covers the active task context before
   continuing
4. Use `--continue` only to resume an incomplete task within the same session,
   not to reuse a large prior context across different tasks

---

## Slash commands available

This module registers the following custom commands. Run them from Claude Code:

| Command            | Purpose                                      |
|--------------------|----------------------------------------------|
| `/token-count`     | Estimate tokens for a file or pasted text    |
| `/optimize-prompt` | Optimize any instruction or prompt block     |
| `/token-audit`     | Full session token budget audit              |

Command definitions live in `.claude/commands/`. See each file for usage.

---

## Reference files

| File                                  | Contents                              |
|---------------------------------------|---------------------------------------|
| `references/estimation-guide.md`     | Detailed token estimation methodology |
| `references/optimization-rules.md`   | Before/after optimization examples   |
| `references/claude-code-tips.md`     | Claude Code-specific token patterns  |

Load a reference file when the relevant command needs deeper guidance.

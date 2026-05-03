# Claude Code Token Tips

Patterns and practices specific to reducing token usage in Claude Code sessions.

---

## Session management

### Compact proactively, not reactively

Run `/compact` every 20–30 turns. Do not wait until the session feels slow.
A timely compact collapses ~8,000 tokens of history into a ~500-token summary.
A neglected session accumulates 50,000+ tokens before you notice.

**Compact trigger heuristic:**
- After completing any discrete task (feature, bug fix, refactor)
- Before switching to a different module or domain
- Any time you paste more than 3 large files in one session

### One session per task

Do not reuse a session across unrelated tasks. The accumulated context from
debugging session A adds dead weight to feature session B.

Correct workflow:
```
Session 1: debug auth middleware → /compact → close
Session 2: implement new endpoint → fresh start
```

### After compacting — verify the summary

After `/compact`, ask: "Summarize what we were working on and what the current
state is." If the summary is missing key context, manually re-inject it before
continuing.

---

## File reading discipline

### Read ranges, not whole files

Claude Code reads entire files by default when given a path. For large files,
specify the range you actually need.

**Expensive (loads entire 500-line file):**
> "Look at models/user.py and tell me if the email field has validation."

**Cheap (loads ~20 lines):**
> "Read models/user.py lines 1–30 (the User model class) and check for email
> validation."

### Avoid directory sweeps for exploration

**Expensive:**
> "Look at all the files in the agents/ directory and understand the structure."

**Cheap:**
> "Read agents/__init__.py and list what is exported."
> Then: "Read agents/user_story_agent.py lines 1–50."

### Defer reference file loading

Do not instruct Claude to read docs or reference files at session start.
Reference them at the point of need.

**Wasteful (loads 3 docs upfront):**
> "Before we start, read docs/architecture.md, docs/api-spec.md, and
> docs/conventions.md."

**Efficient (loads only when needed):**
> "We need to implement the retry logic. Read docs/architecture.md section 4
> on resilience patterns before proceeding."

---

## CLAUDE.md design rules

### Target under 300 tokens

CLAUDE.md is loaded at every session start. Every token in it is paid on every
task, regardless of relevance.

Budget allocation guide:

| Section              | Suggested token budget |
|----------------------|------------------------|
| Stack / context      | 20–30 tokens           |
| Key conventions      | 40–80 tokens           |
| File layout          | 20–40 tokens           |
| Do-not-touch list    | 20–40 tokens           |
| **Total**            | **100–190 tokens**     |

### Use @imports for domain-specific rules

Instead of a monolithic CLAUDE.md, split domain rules into separate files and
import them conditionally:

```markdown
# Root CLAUDE.md (always loaded — keep lean)
Stack: FastAPI + React + PostgreSQL
@claude-code-token-mgmt/CLAUDE.md

# Only reference domain files at the point of need:
# "Before editing the agents module, read @docs/agents-conventions.md"
```

### Purge stale rules

Review CLAUDE.md at the start of each sprint. Rules about completed migrations,
deprecated patterns, or resolved issues add tokens with zero behavioral value.

---

## Slash command discipline

### Keep command files under 200 tokens

Slash command files are loaded when invoked. They do not need extensive
preamble or explanation — Claude Code understands terse directives.

### Do not embed large examples in commands

Reference example files instead:

**Wasteful:**
```markdown
# /add-test
Here is an example of a well-written test:
[100 lines of example test code]
Write a test following this pattern.
```

**Efficient:**
```markdown
# /add-test
Write a pytest test for the specified function.
Follow the pattern in tests/examples/good_test.py.
Include happy path + at least one error case.
```

---

## Token cost by operation (reference)

| Operation                              | Est. token cost |
|----------------------------------------|-----------------|
| Reading a 100-line Python file         | ~800            |
| Reading a 300-line Python file         | ~2,400          |
| Reading a JSON config (50 lines)       | ~400            |
| One /compact (history of 30 turns)     | ~500 (summary)  |
| Generating a 200-line Python module    | ~1,600 (output) |
| Running /token-count on a 200-line file| ~100 (command)  |
| Full /token-audit                      | ~200 (command)  |

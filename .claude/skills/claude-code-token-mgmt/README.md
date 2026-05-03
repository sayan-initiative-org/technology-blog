# claude-code-token-mgmt

Token estimation, optimization, and budget planning for Claude Code sessions.
Drop this directory into your project and import the main CLAUDE.md module.

---

## Directory structure

```
claude-code-token-mgmt/
├── CLAUDE.md                          # Main module — import this
├── README.md                          # This file
├── .claude/
│   └── commands/
│       ├── token-count.md             # /token-count command
│       ├── optimize-prompt.md         # /optimize-prompt command
│       └── token-audit.md             # /token-audit command
└── references/
    ├── estimation-guide.md            # Token estimation methodology + formulas
    ├── optimization-rules.md          # Before/after optimization examples
    └── claude-code-tips.md            # Claude Code session management patterns
```

---

## Installation

### Option A — Full module import

Copy the entire directory into your project root. Then add to your root
`CLAUDE.md`:

```markdown
@claude-code-token-mgmt/CLAUDE.md
```

Claude Code will load the module rules and register the slash commands.

### Option B — Slash commands only

Copy `.claude/commands/` into your project's `.claude/commands/` directory.
The three commands (`/token-count`, `/optimize-prompt`, `/token-audit`) will
be available in any Claude Code session in that project.

### Option C — Rules only (no commands)

Copy the relevant sections from `CLAUDE.md` into your existing project CLAUDE.md.
No directory structure required.

---

## Quick reference

| Command            | What it does                                         |
|--------------------|------------------------------------------------------|
| `/token-count`     | Estimate tokens for a file or pasted text            |
| `/optimize-prompt` | Rewrite any instruction to be 35–60% shorter         |
| `/token-audit`     | Full session audit with prioritized action plan      |

| Reference file              | When to read it                                |
|-----------------------------|------------------------------------------------|
| `estimation-guide.md`       | Need exact formulas or API-based counting      |
| `optimization-rules.md`     | Need examples of before/after optimization     |
| `claude-code-tips.md`       | Need session management or CLAUDE.md patterns  |

---

## Companion Claude.ai skills

This module has three matching Claude.ai Chat skills for the same workflows:

| Skill             | Install path                          |
|-------------------|---------------------------------------|
| token-counter     | skills-package/token-counter/SKILL.md |
| prompt-optimizer  | skills-package/prompt-optimizer/SKILL.md |
| token-flow        | skills-package/token-flow/SKILL.md    |

Install via the Claude.ai skill manager. The skills mirror the slash commands
above for Chat-based workflows.

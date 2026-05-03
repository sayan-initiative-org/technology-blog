# /token-audit

Run a full session token budget audit. Inventories all token-consuming
components in the current Claude Code session and produces a prioritized
action plan.

## Usage

```
/token-audit
/token-audit --verbose
```

`--verbose` includes the full breakdown table and per-section detail.

## Audit steps

### Step 1 — Inventory

Collect and estimate tokens for each component:

| Component                        | How to measure                          |
|----------------------------------|-----------------------------------------|
| Root CLAUDE.md                   | Read file → `chars / 4`                 |
| Imported CLAUDE.md files (@refs) | Read each → `chars / 4`                 |
| Slash command files loaded       | Read `.claude/commands/*.md` → `chars / 4` |
| Current conversation history     | Estimate from turn count × avg message  |
| Pending user message             | Estimate from character count           |

### Step 2 — Build the breakdown table

```
COMPONENT                     TOKENS    % TOTAL   REDUCIBLE
--------------------------    ------    -------   ---------
Root CLAUDE.md                [N]       [X]%      [Y/N]
Imported modules              [N]       [X]%      [Y/N]
Slash commands                [N]       [X]%      [Y/N]
Conversation history          [N]       [X]%      [Y/N]
Current message               [N]       [X]%      [Y/N]
--------------------------    ------    -------   ---------
TOTAL PER TURN                [N]       100%
```

### Step 3 — Identify hotspots

Flag any component exceeding 30% of total as a hotspot.

### Step 4 — Produce action plan

For each hotspot, recommend one action:

| Action    | Apply when                               | Est. saving     |
|-----------|------------------------------------------|-----------------|
| Trim      | Component has filler or redundancy       | 25–50%          |
| Scope     | Always-loaded content rarely needed      | 60–90%          |
| Compact   | Conversation history is large            | 50–70%          |
| Split     | CLAUDE.md exceeds 400 lines              | Load on demand  |
| Restart   | Mixed-topic session, history is stale    | 100% of history |

### Step 5 — Output summary

```
TOKEN AUDIT — [timestamp]
=========================

Current total per turn: [N] tokens
Target (−40%):          [N] tokens

HOTSPOTS
--------
1. [Component] — [N] tokens ([X]%) — Action: [Trim/Scope/Compact]
2. ...

PRIORITY ACTIONS
----------------
1. Run /optimize-prompt on [component] → est. saving: ~[N] tokens
2. Run /compact now → est. saving: ~[N] tokens
3. ...

NEXT STEPS
----------
- /optimize-prompt [file] to act on action 1
- /token-count [file] to verify savings after edit
```

## Reference

For session management patterns and budget targets, read:
`references/claude-code-tips.md`

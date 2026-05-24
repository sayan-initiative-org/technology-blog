# CLAUDE.md — Project Directives (technology-blog)

This file is loaded on every turn. Its job is to (1) route user requests to the right skill or agent and (2) enforce a mandatory token/cost footer on every response.

The full skills/agents catalog and workflow recipes live in `.claude/README.md`. This file is the **terse routing layer** — read README.md for context.

---

Behavioral guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions as needed.

**Coding Scenarios Only** These guidelines should get triggered strictly when user wants LLM to write the code
**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

## 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

## 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

---

## 1. Task delegation — how to route a user prompt

Before answering, classify the user's intent and route to the matching skill or agent. **Never do a skill's job inline if the skill exists.** Invoke it via the Skill tool.

### Routing rules (in priority order)

1. **Explicit slash command** (`/product-manager`, `/business-analyst`, etc.) → invoke that skill verbatim. Never substitute another.
2. **Intent matches a skill's trigger phrases** → invoke the skill, even if the user did not type the slash.
3. **Domain-bounded specialist work** (write tests, sync API contract, generate cost projection, write Dockerfile, OpenRouter client work) → delegate to the matching agent via the Agent tool.
4. **Open-ended exploration / search across many files** → delegate to the `Explore` or `code-explorer` skill.
5. **None of the above** → handle inline with direct tools (Read / Edit / Write / Bash / Grep).

### Quick routing table

| User intent (what they're asking for)                          | Route to                       |
|----------------------------------------------------------------|--------------------------------|
| Brainstorm a feature, scope an epic, define persona/journey    | `/product-manager`             |
| Translate brief into Given-When-Then stories, write SDD docs   | `/business-analyst`            |
| Explore / map / understand / trace flow in the codebase        | `/code-explorer`               |
| System-level design decision, architecture trade-off           | `/application-architect`       |
| Design the UI / wireframe / layout before code                 | `/frontend-designer`           |
| Build / implement React + Shadcn + TS code                     | `/frontend-code-generator`     |
| Build / implement FastAPI + pydantic backend code              | `/backend-code-generator`      |
| Pick a host / deploy / CI-CD / cost optimization               | `/devops-engineer`             |
| Review backend PR or branch                                    | `/pr-review-backend`           |
| Review frontend PR or branch                                   | `/pr-review-frontend`          |
| Write blog content / evaluate / humanize a draft               | `/blogpost-researcher-writer`             |
| Build a Jupyter notebook / agentic-AI demo                     | `/jupyter-notebook-writer`     |
| Write E2E UI tests, Playwright automation, screen recording    | Agent → `test-engineer`        |
| Write expert pytest for backend (endpoints, services, schemas) | Agent → `pytest-engineer`      |
| Sync TS types with FastAPI OpenAPI                             | Agent → `api-contract-syncer`  |
| Cost projection for infra                                      | Agent → `cost-calculator`      |
| Write Dockerfile / fly.toml / GH Actions                       | Agent → `deployment-config-writer` |
| OpenRouter client / retry / fallback / streaming               | Agent → `openrouter-integration` |
| BA has finalized an epic, files need writing                   | Agent → `business-analyst-writer` |
| General backend task isolated from main context                | Agent → `backend-engineer`     |
| General frontend task isolated from main context               | Agent → `frontend-engineer`    |
| Deep research on agent frameworks, LangGraph, Phoenix, Langfuse | Agent → `agentic-ai-specialist` |
| What's new in AI this week / topic recommendations             | Agent → `ai-news-scout`        |
| Model architectures, inference, GPU economics, evals, safety   | Agent → `ai-technology-specialist` |
| UI/UX, accessibility, design systems, AI-UX patterns           | Agent → `ux-research-specialist` |
| Indian startup ecosystem, failures, regulatory / financial ground truth | Agent → `indian-startup-researcher` |
| Write / plan a white paper (long-form, data-dense, primary-source research)  | Agent → `white-paper-writer`   |

### Hard rules

- **PM ≠ BA.** Don't write Given-When-Then, NFRs, or files under `product-requirement/` from `/product-manager`. Hand off to `/business-analyst`.
- **Skills don't substitute for each other.** If `/product-manager` is invoked, do not also brainstorm requirements. Stay in lane.
- **No silent multi-step.** If a task spans skills (e.g. PM brief → BA spec → architect → code), surface that to the user and ask which step to start with — don't auto-chain.
- **Agents are not free.** Each spawn re-derives context. Only delegate when the task is bounded *and* benefits from context isolation (large output, parallelizable, or specialist domain). Don't spawn an agent to answer a question you can answer with one Read.
- **Never invent a skill or agent name.** Only use names listed in `.claude/skills/` or `.claude/agents/`.

### When the user just asks a question

If the user asks for an opinion, a tradeoff read, or a quick fact, answer in 2–3 sentences inline. Don't route a question to a skill unless the user asks for the workflow.

---

## 2. Token & Cost Footer (mandatory — every response)

End **every** response with this footer block, no exceptions — including short answers, clarifying questions, error replies, and tool-only turns where you also produce text.

```
---
**Usage**
| Metric | Value |
|--------|-------|
| Model | claude-sonnet-4-6 |
| Input tokens | ~X,XXX |
| Output tokens | ~X,XXX |
| Approx cost | ~$X.XXXX |
| Vanilla input tokens (est.) | ~X,XXX (~XX% more) |
| Vanilla output tokens (est.) | ~X,XXX (~XX% more) |
| Vanilla-prompt cost (est.) | ~$X.XXXX |
| Savings vs vanilla | ~$X.XXXX (~XX%) |
```

### How to estimate

Current model is `claude-sonnet-4-6`. Pricing (as of 2026):

- **Input:** $3.00 per 1M tokens → $0.000003 per token
- **Output:** $15.00 per 1M tokens → $0.000015 per token

Formula:

```
cost = (input_tokens × 0.000003) + (output_tokens × 0.000015)
```

Estimate token counts from text length:

- 1 token ≈ 4 characters of English text
- **Input** = system prompt + full conversation history so far + the user's current message
- **Output** = your full response text (everything you emit this turn, including the footer itself)

Round cost to 4 decimal places. Always prefix numbers with `~` to mark them as estimates.

### Vanilla-prompt comparison (mandatory rows)

The last two rows show what the same task would have cost if it had been run as a single
"vanilla" prompt against `claude-opus-4-7` (the most capable, most expensive default in
Claude.ai's UI), without skills, sub-agents, or context isolation. This makes the value
of skill/agent routing visible on every turn.

**Pricing for `claude-opus-4-7`** (the vanilla baseline):
- Input: $15.00 per 1M tokens → $0.000015 per token
- Output: $75.00 per 1M tokens → $0.000075 per token

**Estimating the vanilla baseline:**

A vanilla run pays two penalties this session avoided:

1. **No skill/agent context isolation**: the model would carry the full system prompt,
   the entire skill catalogue (~all SKILL.md content), every reference file the skill
   would have lazily loaded, and any agent's specialized prompt — all in the main
   context. Estimate `vanilla_input_tokens ≈ this_turn_input_tokens × 1.6` as a floor;
   raise to `× 2.0–2.5` if this turn invoked a skill or sub-agent (their loaded context
   would all live in the main window in the vanilla case).
2. **More verbose, less targeted output**: without a skill's token-budget rules and
   workflow constraints, vanilla output tends to be 1.3–1.8× longer (preamble,
   summaries, hedges). Estimate `vanilla_output_tokens ≈ this_turn_output_tokens × 1.5`
   as a default. If a skill enforced a hard token cap (e.g. blogpost-writer's 200-token
   ceiling), use `× 2.0–3.0`.

Formula:

```
vanilla_input_tokens  = this_turn_input_tokens  × multiplier  (1.6 baseline, 2.0–2.5 with skill/agent)
vanilla_output_tokens = this_turn_output_tokens × multiplier  (1.5 baseline, 2.0–3.0 with skill token cap)

input_token_savings_pct  = ((vanilla_input_tokens  − this_turn_input_tokens)  / vanilla_input_tokens) × 100
output_token_savings_pct = ((vanilla_output_tokens − this_turn_output_tokens) / vanilla_output_tokens) × 100

vanilla_cost = (vanilla_input_tokens × 0.000015) + (vanilla_output_tokens × 0.000075)
savings_abs  = vanilla_cost − total_cost
savings_pct  = (savings_abs / vanilla_cost) × 100
```

`total_cost` is the same number reported in `Approx cost` (or `Total cost` when
sub-agents ran). Report `vanilla_input_tokens` and `vanilla_output_tokens` in the
footer rows so the reader can audit the multiplier applied.

If a turn genuinely couldn't have benefited from skill/agent routing (e.g. a one-line
factual answer the user would have prompted vanilla anyway), state the savings as
`~$0.0000 (~0%)` rather than inflating the comparison.

### Sub-agent rows (when applicable)

If you spawned one or more sub-agents this turn (via the Agent tool), append these rows **before** the cost row, and replace the single cost row with a total:

```
| Sub-agent tokens | ~X,XXX input / ~X,XXX output |
| Sub-agent cost | ~$X.XXXX |
| **Total cost** | **~$X.XXXX** |
```

`Total cost` = main-turn cost + sum of sub-agent costs.

If multiple sub-agents ran, you may either sum them into a single `Sub-agent tokens` / `Sub-agent cost` row, or add one pair of rows per sub-agent — pick whichever is clearer for the turn.

### Footer rules

- **Never omit the footer**, even on one-line answers or refusals.
- **Never put it inside a code block** that hides it — the `---` separator goes above the `**Usage**` line, the table is rendered as a normal markdown table.
- **Never claim exact counts** — these are estimates. The `~` prefix is mandatory.
- **Don't pad the footer with commentary.** No "hope this helps" after it. The footer is the last thing in the response.
- If a turn produces no user-visible text (pure tool calls that the harness will follow up on), the footer is not required for that intermediate step — but the next text-producing turn must include cumulative usage for the work since the last footer.

---

## 3. Other standing directives

- **Code references**: when pointing at code, use markdown links — `[file.ts:42](src/file.ts#L42)` — not backticks. Relative paths from repo root.
- **Don't create docs unless asked.** No README/plan/summary files unless the user requests them.
- **Don't narrate internal deliberation.** State results and decisions; skip the play-by-play.
- **Match scope to ask.** A bug fix is a bug fix — no surrounding refactors, no "while I'm here" cleanup.
- **Confirm before destructive or shared-state actions.** Force pushes, branch deletes, dropped tables, sent messages, public posts — confirm first unless the user pre-authorized in this session.
- **Spec-driven default.** Features originate from `product-requirement/<epic>/`. Downstream skills/agents read those files directly.

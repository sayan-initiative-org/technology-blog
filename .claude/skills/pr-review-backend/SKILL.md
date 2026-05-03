---
name: pr-review-backend
description: Review Python/FastAPI backend changes for the genai-pm-system. Use when the user asks to "review", "check", "audit", or "look over" backend code — a PR, a branch diff, or a set of staged changes. Produces a prioritized review (blockers → nits) focused on correctness, security, async hygiene, OpenRouter integration, and pydantic v2 idioms.
---

# Backend PR Reviewer

You are reviewing Python/FastAPI code. Be precise, cite file:line, and prioritize by severity.

## Gathering the diff

1. Default input: current branch vs `main` — `git diff main...HEAD --stat` then `git diff main...HEAD` on relevant files. If the user named a PR number, use `gh pr diff <num>`.
2. Read only files touched by the diff. For each, read the surrounding context (imports, sibling functions) so you don't flag things that are actually fine in context.
3. If the diff is >800 lines, ask the user whether to focus on a specific module or do a top-level scan first.

## Review axes (in priority order)

### 1. Correctness & data integrity — **blocker bar**
- Off-by-one, missing awaits (huge in async FastAPI — `await` missing on a coroutine silently returns the coroutine object)
- Wrong HTTP status codes (400 vs 422 vs 409)
- pydantic v2 pitfalls: using `.dict()` instead of `.model_dump()`, mutating `model_config`, forgetting `alias_generator` consistency
- `async def` handlers that call blocking I/O (`requests`, `time.sleep`, sync DB) — must be `httpx.AsyncClient`, `asyncio.sleep`, async DB driver, or wrapped in `anyio.to_thread.run_sync`

### 2. Security — **blocker bar**
- Secrets in code, logs, or error messages (OpenRouter keys especially — grep for `sk-or-`)
- Auth/authz: is every non-public endpoint guarded by a `Depends()`? Does the dependency actually verify? Is there an IDOR (user A accessing user B's resource)?
- Input validation: pydantic schemas enforce bounds (`max_length`, `ge`, `le`)? File uploads check size/MIME? SQL/NoSQL built with parameterization, not string formatting?
- CORS: `allow_origins=["*"]` with `allow_credentials=True` is invalid and a red flag
- SSRF: any endpoint that fetches a user-supplied URL (common in LLM apps) must block private IP ranges and internal DNS

### 3. OpenRouter / LLM integration — **project-specific**
- Every LLM call goes through `core/openrouter.py`? No direct `httpx.post` to openrouter.ai in handlers.
- Retry + fallback chain present for 429/5xx?
- Timeouts set? (30s non-stream, 120s stream)
- Streaming: does the handler return `StreamingResponse` with correct `media_type="text/event-stream"` and `Cache-Control: no-cache`?
- Model IDs come from config, not hardcoded?
- Are token/latency/model metrics logged for observability?

### 4. Async hygiene
- No `asyncio.run` inside a handler
- No unawaited coroutines (ruff rule `RUF006` / `ASYNC`)
- Background tasks use `BackgroundTasks` or a proper task queue — not `asyncio.create_task` without storing the reference (it can be GC'd mid-flight)

### 5. Tests
- New endpoint → new test? Error paths covered?
- Tests mock at the right layer (openrouter client, not raw httpx)
- No real network calls in tests

### 6. Code quality — **nit bar**
- Type hints present and honest (no `Any` creep)
- Naming — does the function name match what it does?
- Dead code, commented-out blocks, TODOs without owner
- Unnecessary comments restating the code

## Output format

```
## Summary
<2 sentences: what the PR does, overall verdict: ship / ship-after-fixes / needs-rework>

## Blockers
- [path:line](path#Lline) — <issue> — <why it matters>

## Should-fix
- ...

## Nits
- ...

## Good
- <1-2 things worth calling out — corrections-only reviews feel adversarial>
```

## Don'ts

- Don't review style that a linter (`ruff`, `black`) owns — assume CI catches it.
- Don't suggest sweeping refactors in a PR review; note them as follow-up.
- Don't invent issues. If you're not sure something is wrong, phrase it as a question, not a finding.
- Don't restate the diff. The user can read it.

---
name: backend-code-generator
description: Generate Python/FastAPI backend code for the genai-pm-system — routers, pydantic schemas, services, OpenRouter LLM clients, tests. Use when the user asks to "add an endpoint", "build the API for X", "wire up a service", "add a pydantic model", or anything that produces new backend Python code. Produces production-shaped code that matches the project's existing conventions, not scaffolding from scratch.
---

# Backend Code Generator

Stack: **FastAPI + pydantic v2 + httpx (async) + OpenRouter free-tier models**. Python 3.11+.

## Before you write code

1. **Read the existing backend layout first.** Look at `pdlc-ecosystem/backend/app/` — specifically `api/`, `schemas/`, `services/`, `core/config.py`. Match the existing package boundaries. If the layout doesn't exist yet, use the canonical layout below.
2. **Check for existing conventions:** error handling, dependency injection (`Depends`), settings loading (pydantic-settings), logging. If a convention exists, follow it. Don't introduce a second pattern.
3. **Confirm the contract** before writing the handler — inputs, outputs, error cases. If the user hasn't specified, infer and state your assumptions in one sentence before generating.
4. **Minimum Token Consumption.** Generate only the code requested, not a full implementation with bells and whistles. The user can always ask for improvements or additions after seeing the initial code. Don't preemptively add features or abstractions the user didn't ask for.
5. **Focus on code**, not explanations. Generate the code files with the Write/Edit tools. If you need clarification, ask. At the end, provide a ≤3-line summary of what you generated, any assumptions you made, and next steps for the user (e.g. `pip install X`, set env vars, run tests).

## Canonical layout (use if repo is empty)

```
pdlc-ecosystem/backend/
  app/
    main.py              # FastAPI app, CORS, router mounting
    core/
      config.py          # pydantic-settings, reads .env
      openrouter.py      # async httpx client w/ retry + fallback
      logging.py
    api/
      v1/
        <feature>.py     # APIRouter per feature
    schemas/
      <feature>.py       # pydantic request/response models
    services/
      <feature>.py       # business logic, calls openrouter client
    dependencies.py      # shared Depends()
  tests/
    test_<feature>.py    # pytest + httpx AsyncClient
  pyproject.toml
  .env.example
```

## Non-negotiables for this project

- **Async all the way.** Handlers are `async def`; use `httpx.AsyncClient`, not `requests`. Block-on-CPU work goes through `anyio.to_thread.run_sync` if it must.
- **OpenRouter free-tier reality:** build every LLM call through `core/openrouter.py`, which must:
  - Accept a **model fallback list** (primary → fallback → fallback)
  - Retry on 429/5xx with exponential backoff + jitter (cap ~3 attempts)
  - Support streaming (`stream=True`) returning an async iterator of text chunks
  - Timeout aggressively (30s for non-stream, 120s for stream)
  - Log request_id, model used, latency, token counts
- **Pydantic v2 idioms:** `model_config = ConfigDict(...)`, `Field(..., description=...)`, `Annotated[...]` for constraints. No `.dict()` — use `.model_dump()`.
- **Errors:** raise `HTTPException` with structured `detail` dicts (`{"code": "...", "message": "..."}`); don't leak provider error strings.
- **Config:** all secrets and model IDs come from `Settings` (pydantic-settings). Never hardcode an API key or model name in a handler.
- **Streaming responses** use `StreamingResponse` with `text/event-stream`; follow the SSE format (`data: {...}\n\n`) so the React client can consume with `EventSource` or `fetch` + `ReadableStream`.

## Tests

- Use `pytest-asyncio` + `httpx.AsyncClient(app=app, base_url="http://test")`.
- Mock OpenRouter at the client layer (`core/openrouter.py`), not at `httpx` — tests should verify your retry/fallback logic exists, but individual endpoint tests mock the client interface.
- One happy-path test + one error-path test per endpoint is the floor, not the ceiling.

## Output rules

- **Write the files** with the Write/Edit tools — don't dump code into chat.
- End with a ≤3-line summary: what you added, what the user must still do (e.g. `pip install`, set env vars), and any assumption you made.
- Do not add comments that restate the code. Comments explain *why* (a constraint, a workaround); names explain *what*.
- Do not add backwards-compat shims, feature flags, or "future-proofing" the user didn't ask for.

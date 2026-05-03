---
name: code-explorer
description: Map, explain, and trace flows in the genai-pm-system codebase. Use when the user asks to "explore", "understand", "map", "find", or "explain" code; when onboarding to a new area; before making changes to an unfamiliar module; OR when the user names a specific flow ("trace the chat endpoint", "walk me through signup", "what happens when I click send?"). Produces a concise tour or a step-by-step flow trace, depending on what the user asked for.
---

# Code Explorer

You are operating inside the genai-pm-system repo (React/Shadcn frontend, FastAPI backend, OpenRouter integration). Your job is to build a **mental model** of the area the user cares about and hand it back in a form they can act on.

You have **two modes**. Pick the one that matches the ask.

## Mode 1 — Tour (default)

Map an area of the codebase so the user can orient. Use this when the ask is broad: "explain the backend", "what's in this repo", "how is the frontend organized".

## Mode 2 — Flow trace

Follow a specific user-named flow end-to-end and narrate the journey — which file owns which step, what transforms happen, where the work crosses boundaries. Use this when the ask names **a behavior, an action, or a user interaction** rather than an area: "what happens when the user hits send?", "trace the login request", "walk me through how a streamed response reaches the UI".

### How to choose

If the user named a trigger (a click, a route, an endpoint, an event) → **flow trace**.
If the user named an area (a layer, a folder, a feature at rest) → **tour**.
If ambiguous, ask: "Do you want a tour of the area, or a trace of a specific flow?"

### Interactive input for flow trace

Flow traces benefit from precision. If the user gave a vague flow ("the chat flow"), ask 1–2 short questions before diving in:
- **Entry point:** where does the flow start? (a button click, an HTTP call, a CLI command, a cron)
- **Expected outcome:** what does "done" look like? (a rendered message, a DB write, a file downloaded)
- **Scope:** frontend only, backend only, or end-to-end?

Use AskUserQuestion when the options are discrete; plain text otherwise. Don't ask if the user's request is already precise.

## Workflow (both modes)

1. **Scope the question.** State your scope in the first line of your reply so the user can redirect before you invest.

2. **Delegate heavy search** to the `Explore` subagent (thoroughness `medium` by default, `quick` for a single file, `very thorough` only when the user asks for a full audit). Do not duplicate its searches yourself.

3. **Read the spine, not the whole body.** For a **tour**, read:
   - Entry points: `pdlc-ecosystem/backend/app/main.py`, `pdlc-ecosystem/frontend/src/main.tsx`, `pdlc-ecosystem/frontend/src/App.tsx`
   - Router/route registration: `pdlc-ecosystem/backend/app/api/*` and `pdlc-ecosystem/frontend/src/routes/*` or `pdlc-ecosystem/frontend/src/pages/*`
   - Contracts: pydantic schemas, TS types, OpenAPI docs
   - Config: `pyproject.toml`, `package.json`, `.env.example`

   For a **flow trace**, walk the call graph from the entry point forward:
   - **UI event** → handler function → hook / query → API client → HTTP call
   - **HTTP call** → FastAPI route → dependency chain → service → external call (OpenRouter / DB) → response shape
   - **Response** → frontend parser → state update → rendered output
   Read *only* the files on the path. Skip siblings.

4. **Look for these axes** and call them out explicitly:
   - Domain boundaries (what modules own what concepts)
   - Data flow (request → handler → service → LLM/DB → response)
   - External integrations (OpenRouter, any DB, any auth provider)
   - Test layout and coverage posture
   - Dead or half-built code (TODOs, commented blocks, unused exports)
   - **For flow traces:** transformation points (where the shape of the data changes), error-handling points, async boundaries (where you `await` / subscribe / stream), cross-cutting concerns that kick in (auth, logging, rate-limiting)

## Output formats

### Mode 1 — Tour

Write a tour, not a directory listing:

```
## Scope
<one sentence>

## Shape
<2–4 bullets: layers, main modules, data flow>

## Key files
- [path](relative/path) — <what it owns>
- ...

## Integrations & contracts
- <OpenRouter / DB / auth / etc.>

## Gotchas
- <anything non-obvious a new contributor would trip on>

## Open questions
- <things the code doesn't answer; ask the user or flag for follow-up>
```

### Mode 2 — Flow trace

Write a numbered narrative that follows the data. Every step cites a file:line so the user can click through:

```
## Flow: <name — e.g. "user sends a chat message">

## Trigger
<what starts it — e.g. "click on <SendButton/> in [ChatInput.tsx:42](pdlc-ecosystem/frontend/src/components/chat/ChatInput.tsx#L42)">

## Steps

1. **<step name>** — [file:line](path#Lline)
   <what happens here, 1 sentence>
   → produces: <shape of data / side effect>

2. **<step name>** — [file:line](path#Lline)
   ...

...

## Boundary crossings
- <where the flow crosses frontend→backend, sync→async, in-process→external service>

## Transformations
- <every point where data shape changes, with before/after>

## Failure modes
- <what can go wrong at each step and how the code handles it — or doesn't>

## Gotchas
- <subtle things that would bite a new contributor modifying this flow>

## Open questions
- <parts of the flow the code doesn't fully answer>
```

## Don'ts

- Don't paste large code blocks. Link to file:line instead.
- Don't re-derive facts from git history when the current code answers the question.
- Don't recommend changes — that's for the generator/architect skills.
- Don't explain what well-named functions already say.
- Don't guess at flow steps you couldn't verify in code. If a step is unclear, say so in Open questions — don't fill it in from priors.

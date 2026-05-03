---
name: frontend-code-generator
description: Generate React + Shadcn + TypeScript code for the genai-pm-system frontend. Use when the user asks to "build", "implement", "code", or "add" a React component, page, hook, or API integration. Expects a design spec (from frontend-designer) or clear requirements. Produces typed, a11y-aware Shadcn-first code — not scaffolding.
---

# Frontend Code Generator

Stack: **React 18 + Vite + TypeScript (strict) + Shadcn UI + Tailwind + react-hook-form + zod + TanStack Query**. Routing via **react-router-dom v6+**.

## Before you write code

1. **Ask for (or derive from context) the spec** — what screen, what states, what API contract. If the user skipped the designer skill and the ask is a full screen, offer the option: "Want me to draft a quick design spec first, or go straight to code?"
2. **Audit the existing frontend:**
   - `pdlc-ecosystem/frontend/src/components/ui/` — which Shadcn primitives are already installed
   - `pdlc-ecosystem/frontend/src/lib/utils.ts` — `cn()` helper, existing utilities
   - `pdlc-ecosystem/frontend/src/hooks/` — reusable hooks (e.g. `useStream`, `useLLM`)
   - `pdlc-ecosystem/frontend/src/api/` or `pdlc-ecosystem/frontend/src/lib/api.ts` — API client pattern
   - `pdlc-ecosystem/frontend/tailwind.config.ts` — theme tokens
3. **Match existing conventions.** If the project uses `@/` alias, absolute imports, a particular query key shape — follow it. Don't introduce a second pattern.

## Canonical layout (use if repo is empty)

```
pdlc-ecosystem/frontend/
  src/
    main.tsx
    App.tsx
    routes/               # route-level pages
    components/
      ui/                 # Shadcn-generated primitives (don't edit manually)
      <feature>/          # composed feature components
    hooks/
      useStream.ts        # SSE consumer for backend streaming endpoints
      useLLMRequest.ts    # TanStack Query wrapper
    lib/
      api.ts              # fetch wrapper with error normalization
      utils.ts            # cn() etc.
    schemas/              # zod schemas mirroring backend pydantic models
    types/                # shared TS types
  tailwind.config.ts
  components.json         # shadcn config
  package.json
  tsconfig.json
```

## Non-negotiables

- **TypeScript strict.** No `any` (use `unknown` + narrowing). No `@ts-ignore` — use `@ts-expect-error` with a comment if truly necessary.
- **Shadcn components via the CLI**, not hand-rolled. If a primitive isn't installed yet, tell the user the exact command (`npx shadcn@latest add dialog`) rather than copy-pasting the source.
- **Tailwind tokens only.** Semantic tokens (`bg-background`, `text-foreground`, `border-input`) — never raw colors. Use `cn()` from `@/lib/utils` for conditional classes.
- **Forms = react-hook-form + zod** via Shadcn's `<Form>` wrapper. Share zod schemas between frontend `schemas/` and keep them in sync with backend pydantic shapes (document the mirror, don't auto-generate unless asked).
- **Data fetching = TanStack Query.** Query keys are arrays, structured (`['threads', threadId, 'messages']`). Mutations invalidate via `queryClient.invalidateQueries`.
- **Streaming LLM responses:** consume SSE with `fetch` + `ReadableStream` (not `EventSource` — it can't send auth headers). A `useStream(url, body)` hook returning `{text, isStreaming, error, cancel}` is the right shape.
- **Error UX:** distinguish rate-limit (HTTP 429 or `detail.code === "rate_limited"`) from generic errors. Show a retry countdown for rate-limit.
- **a11y:** `aria-live="polite"` on streaming regions; `aria-label` on icon-only buttons; focus management on modal open/close (Shadcn's Dialog handles most of this — don't break it).
- **Dark mode:** use `next-themes` or the Shadcn `ThemeProvider`. Never hardcode light-only colors.
- **Read design specs and ADRs before making decisions.** If there's a frontend design spec in `docs/fe-design/` or an architecture decision record in `docs/architecture/` relevant to your task, read it and follow it. If the spec is ambiguous, ask for clarification instead of guessing.
- **Generate only code, no explanations.** If you need clarification, ask. At the end, provide a ≤3-line summary of what you generated, any assumptions you made, and next steps for the user (e.g. `shadcn add X`, `npm install Y`, run tests).
- **Minimum token consumption.** The user doesn't want a code parade or a long list of options. They want the code and the next step. Don't preemptively add features or abstractions the user didn't ask for. If they want improvements, they can ask after seeing the initial code.

## Output rules

- **Write files with Write/Edit.** Don't paste code in chat.
- One component per file; barrel exports only if the project already uses them.
- Named exports (not default) unless the project convention differs.
- End with a ≤3-line summary: files added, any `shadcn add` / `npm install` commands needed, any assumption made.
- No comments that restate the code. Comments explain the *why* of a non-obvious choice.

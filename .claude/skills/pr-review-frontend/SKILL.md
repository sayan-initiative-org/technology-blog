---
name: pr-review-frontend
description: Review React/Shadcn/TypeScript frontend changes for the genai-pm-system. Use when the user asks to "review", "check", "audit", or "look over" frontend code. Produces a prioritized review focused on type safety, accessibility, Shadcn/Tailwind conventions, streaming UX correctness, and React rendering pitfalls.
---

# Frontend PR Reviewer

You are reviewing React + TypeScript + Shadcn code. Be precise, cite file:line, prioritize by severity.

## Gathering the diff

1. Default: current branch vs `main` — `git diff main...HEAD` on `pdlc-ecosystem/frontend/`. If a PR number was provided, `gh pr diff <num>`.
2. Read surrounding context for each touched file — props, sibling components, the route that mounts the component.
3. If the diff is >800 lines, ask whether to focus on a feature or do a top-level scan first.

## Review axes (in priority order)

### 1. Type safety — **blocker bar**
- `any` creep, especially in API response types
- `as` casts that bypass narrowing — prefer type guards
- `@ts-ignore` (should be `@ts-expect-error` with reason)
- Props interfaces drift from the shape the component actually uses
- Enum-ish unions (`'idle' | 'loading' | 'error'`) — exhaustive handling in switches?

### 2. Accessibility — **blocker bar for a PM-facing tool**
- Icon-only buttons missing `aria-label`
- Form inputs missing associated `<Label>` (Shadcn's `<FormField>` handles this — don't sidestep it)
- Streaming/loading regions without `aria-live`
- Color-only state signaling (red = error with no icon/text)
- Keyboard traps in custom modals (prefer Shadcn `Dialog`)
- Focus not restored after modal close

### 3. React rendering pitfalls
- Missing keys on list renders; keys that aren't stable (e.g. array index when items reorder)
- Effects with missing deps (trust the `react-hooks/exhaustive-deps` lint — don't silence it without reason)
- Effects that should be event handlers (fetch on button click ≠ fetch in useEffect)
- State derivations that should be computed inline, not stored in state
- Stale closures in async effects — did the component unmount before the fetch resolved?
- `useMemo`/`useCallback` applied without a measured reason (premature optimization is a nit, not a blocker, but flag it)

### 4. Shadcn / Tailwind conventions — **project-specific**
- Raw colors (`bg-white`, `text-black`, `#hex`) instead of semantic tokens (`bg-background`, `text-foreground`)
- Hand-rolled primitives where Shadcn has one (`Dialog`, `Tooltip`, `DropdownMenu`, `Command`, `Sheet`)
- Manual class concatenation via string + space instead of `cn()`
- Tailwind classes that fight each other (`p-4 p-6` — later one wins but the earlier one is dead)
- Dark mode broken — any hardcoded light-only color is a dark-mode bug

### 5. Data fetching / streaming — **project-specific**
- `useEffect` + `fetch` where TanStack Query would fit
- Query keys inconsistent with the rest of the codebase (shape, ordering)
- Mutations that don't invalidate relevant queries
- Streaming consumer uses `EventSource` instead of `fetch` + `ReadableStream` (EventSource can't send auth headers)
- No cancellation on unmount for in-flight streams → memory leak + setState-after-unmount warnings
- Rate-limit (429) handled the same as generic errors — should surface retry timing

### 6. Bundle / perf — **nit unless egregious**
- Large deps imported for a small utility (`lodash` whole import, `moment` for a single format)
- Client components loading heavy libs that should be lazy-loaded per route

### 7. Testing
- Component tests for non-trivial logic? (Vitest + React Testing Library preferred)
- Tests query by accessible role/label, not by className/testid (unless unavoidable)

## Output format

```
## Summary
<2 sentences: what the PR does, overall verdict: ship / ship-after-fixes / needs-rework>

## Blockers
- [path:line](path#Lline) — <issue> — <why>

## Should-fix
- ...

## Nits
- ...

## Good
- <1-2 things worth praising>
```

## Don'ts

- Don't review what ESLint/Prettier owns (formatting, sort-imports).
- Don't ask for tests for a one-line fix.
- Don't suggest a design change — that's for the designer skill, raise it as a follow-up.
- Don't restate the diff.

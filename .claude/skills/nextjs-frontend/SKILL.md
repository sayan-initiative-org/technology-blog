---
name: nextjs-frontend
description: Implementation patterns for the Next.js App Router frontend in apps/web - server vs client components, data fetching through the generated API client, forms with Zod and server actions, error/loading states, accessibility and Vitest tests. Use when writing or reviewing TypeScript/React code.
---
# Next.js frontend patterns

## Layout
```
apps/web/src/
  app/(app)/<route>/page.tsx      # server component: fetch + render
  app/(app)/<route>/loading.tsx   # skeleton
  app/(app)/<route>/error.tsx     # error boundary ("use client")
  features/<feature>/components/  # feature UI (+ *.test.tsx)
  features/<feature>/actions.ts   # "use server" mutations
  components/ui/                  # shadcn/ui primitives (shared)
  lib/api.ts                      # configured @repo/api-client instance (server-side auth header)
```

## Data
- Read in Server Components with the generated client; pass plain data to client components.
- Mutations via Server Actions that call the API, then `revalidatePath`/`revalidateTag`.
- Map API errors by `code` to user-facing messages in one place (`lib/errors.ts`). Never show raw messages from 5xx.
- No secrets in `NEXT_PUBLIC_*`. Runtime config via env read on the server.

## Forms
React Hook Form + Zod schema mirrored from the API schema; disable submit while pending; show field errors from 422s.

## UX states (every data view)
loading (skeleton) · empty (helpful CTA) · error (retry) · forbidden (explain, no data leak) · success.

## Accessibility
Semantic landmarks, one `h1` per page, labels for inputs, focus management after dialogs/navigation,
visible focus ring, color contrast AA, test with keyboard only.

## Tests
- Vitest + Testing Library: query by role/label, test behavior not implementation; MSW for API mocking in unit tests.
- Playwright e2e covers the full user story against the real API (see testing-strategy).

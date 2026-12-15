---
name: prototype-nextjs
description: Conventions for building clickable, mock-data Next.js prototypes in apps/web that are preview-deployed per PR for stakeholder review. Use when prototyping a UI flow from a PRD or when asked to mock up screens.
---
# Clickable Next.js prototypes

## Where and how
- Route group: `apps/web/src/app/(prototypes)/proto/<issue>-<slug>/…` → URL `/proto/<issue>-<slug>`.
- The `(prototypes)` layout renders only when the **runtime** server env `ENABLE_PROTOTYPES=true` (set by Helm in dev +
  preview; the same image ships to prod with it off), otherwise `notFound()`:
  ```tsx
  // apps/web/src/app/(prototypes)/layout.tsx
  import { notFound } from "next/navigation";
  export const dynamic = "force-dynamic"; // read env per request, not at build time
  export default function PrototypeLayout({ children }: { children: React.ReactNode }) {
    if (process.env.ENABLE_PROTOTYPES !== "true") notFound();
    return (<><div role="status" className="bg-amber-100 p-2 text-center text-sm">PROTOTYPE – mock data</div>{children}</>);
  }
  ```
- Data: `mock-data.ts` in the prototype folder, typed with the *intended* shapes (these types inform the API contract).
  Simulate latency/errors with a query param (`?state=loading|empty|error`) so reviewers can see every state.
- Components: reuse `src/components/ui` (shadcn/ui). Layout and copy should look real; pixel-polish is not required.

## Must include
1. An index page listing each screen and the user story/AC it demonstrates.
2. The main happy path clickable end-to-end, plus empty / loading / error / no-permission states.
3. Realistic copy (no lorem ipsum) — copy is part of what stakeholders approve.
4. `README.md`: routes, AC coverage, decisions made, open design questions for the reviewer.

## Review loop
PR from `proto/<issue>-<slug>` with label `preview` → `preview.yml` deploys to namespace `pr-<number>` and comments
the URL → stakeholders comment on the PR → iterate → human applies `approved:prototype` on the issue.
After approval the prototype folder is kept for reference until /deliver, then deleted.

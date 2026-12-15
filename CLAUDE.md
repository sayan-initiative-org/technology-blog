# Project context for Claude Code

Monorepo: **Next.js (TypeScript) web app** + **FastAPI (Python) API** on **Postgres**,
shipped as containers to **Kubernetes via Helm** (dev → staging → prod) by **GitHub Actions**.
Requirements, plans and status live in **GitHub Issues + Projects**.

## Layout
```
apps/web/          Next.js 15 App Router, TypeScript strict, pnpm      → see apps/web/CLAUDE.md
apps/api/          FastAPI, SQLAlchemy 2 (async), Alembic, uv           → see apps/api/CLAUDE.md
packages/api-client/  TS client GENERATED from apps/api OpenAPI (never hand-edit)
deploy/helm/app/   One chart, values-{dev,staging,prod}.yaml
docs/prd/          PRDs            (docs/prd/<issue>-<slug>.md)
docs/design/       Tech specs      (docs/design/<issue>-<slug>.md)
docs/adr/          Architecture decision records (NNNN-title.md)
docs/runbooks/     Ops runbooks
.claude/           agents, skills, commands, hooks (the agentic SDLC)
```

## Commands (always use make targets — they are the contract with CI)
| Task | Command |
|---|---|
| First-time setup | `make setup` |
| Run locally (db + api + web) | `make dev` |
| Lint / format check | `make lint` |
| Type check | `make typecheck` |
| Unit + integration tests | `make test` (or `make test-api`, `make test-web`) |
| E2E tests (Playwright) | `make e2e` |
| Regenerate TS API client | `make client` |
| New DB migration | `make migration m="describe change"` |
| Everything CI runs | `make verify` |

## Definition of Done (every code change)
1. `make verify` passes locally.
2. Every acceptance criterion in the issue maps to at least one test (see testing-strategy skill).
3. API changes: OpenAPI updated → `make client` run → web uses the generated client.
4. DB changes: new Alembic migration, backward-compatible (expand/contract).
5. No secrets, no `TODO` without an issue number, no disabled tests.
6. Docs updated: PRD/tech spec status, ADR if an architectural choice was made, runbook if ops changed.

## SDLC workflow (human gate after every phase)
`/intake → /prd → /prototype → /design → /implement → /test → /review → /release → /deploy-verify → /deliver`
Run `/status <issue>` any time. Phase state is tracked with labels on the GitHub issue:
- `phase:*` labels — set by agents to show where work is.
- `approved:*` labels — **set only by humans**. Agents must never add, remove or fake an `approved:*` label
  (a hook and a GitHub workflow both enforce this). If a required approval is missing: STOP and ask.

## Working rules for all agents
- Read the issue, PRD and tech spec before changing code. If acceptance criteria are ambiguous, ask — don't guess.
- Small, reviewable changes. One branch per issue: `feat/<issue>-<slug>`, `fix/<issue>-<slug>`.
- Conventional Commits (`feat(api): …`, `fix(web): …`) — release notes are generated from them.
- Never push to `main`, never force-push, never merge PRs, never deploy to staging/prod — humans do that.
- Prefer delegating to the specialist subagent for each role (see `.claude/agents/`).
- When you repeat a mistake a reviewer corrected, propose a one-line rule for this file in your summary.

## Lessons learned
<!-- /deliver appends short, durable rules here after each feature. Keep this list under 30 lines. -->

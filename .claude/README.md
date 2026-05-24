# `.claude/` — Skills & Agents for genai-pm-system

This directory configures Claude Code for this project: **React + Shadcn frontend, Python + FastAPI backend, OpenRouter free-tier LLMs**.

## Layout

```
.claude/
├── skills/                          # user-invoked workflows (/skill-name)
│   ├── product-manager/             # strategy & ideation → product brief (no SDD docs)
│   ├── business-analyst/            # requirements engineering → SDD docs via writer agent
│   ├── code-explorer/               # map & explain the codebase; flow tracing
│   ├── application-architect/       # interactive system-level design decisions
│   ├── frontend-designer/           # UI/UX spec before code
│   ├── frontend-code-generator/     # React/Shadcn/TS implementation
│   ├── backend-code-generator/      # FastAPI/pydantic implementation
│   ├── devops-engineer/             # interactive: hosting, CI/CD, cost optimization
│   ├── pr-review-backend/           # Python/FastAPI PR review
│   └── pr-review-frontend/          # React/TS PR review
└── agents/                          # specialist subagents (delegated via Agent tool)
    ├── business-analyst-writer.md   # writes EPIC.md + US-*.md under product-requirement/
    ├── backend-engineer.md          # general backend implementer
    ├── frontend-engineer.md         # general frontend implementer
    ├── openrouter-integration.md    # OpenRouter client specialist
    ├── test-engineer.md             # UI automation — Playwright E2E, recording, POM, HTML reports
    ├── pytest-engineer.md           # expert pytest for backend — consent gate before writing
    ├── api-contract-syncer.md       # keep FE/BE types in sync
    ├── cost-calculator.md           # live-pricing monthly infra cost projections
    └── deployment-config-writer.md  # Dockerfiles, fly.toml, CI workflows, runbooks
```

## PM ↔ BA responsibility split

| Responsibility                                        | PM  | BA  |
|-------------------------------------------------------|:---:|:---:|
| Persona definition & user journey mapping             | ✅  |     |
| Feature ideation (usability / UX / USP angles)        | ✅  |     |
| Outcome framing, prioritization, scope (in/out)       | ✅  |     |
| Strategic anomaly detection (persona↔feature, drift)  | ✅  |     |
| Domain research (competitors, standards, conventions) |     | ✅  |
| Clarifying questions to users (requirements-level)    |     | ✅  |
| Given-When-Then acceptance criteria                   |     | ✅  |
| Behavioral contracts & NFRs (concrete numbers)        |     | ✅  |
| Requirements anomaly detection (ambiguity, contradictions, missing NFRs, untestable criteria) | | ✅ |
| Traceability validation (story → epic → acceptance)   |     | ✅  |
| Writing files under `product-requirement/`            |     | ✅  |

## When to use what

```
User intent                                        → Invoke
─────────────────────────────────────────────────────────────────────
"Brainstorm a feature / what should we build?"     → /product-manager
"Translate brief into requirements / write stories"→ /business-analyst
"Explore / understand / find in the code"          → /code-explorer
"Trace the flow when X happens"                    → /code-explorer
"How should we design / architect X?"              → /application-architect
"Design the UI for X"                              → /frontend-designer
"Build / implement the React side"                 → /frontend-code-generator
"Build / implement the backend side"               → /backend-code-generator
"Pick a host / deploy / estimate infra $"          → /devops-engineer
"Set up CI/CD / write a Dockerfile"                → /devops-engineer
"Review this PR / branch (backend)"                → /pr-review-backend
"Review this PR / branch (frontend)"               → /pr-review-frontend
```

## Typical workflows

**Greenfield feature (full path):**
1. `/product-manager` → brainstorm persona/journey/outcome, produce **product brief** (no SDD yet)
2. `/business-analyst` → research domain, ask clarifying Qs, detect requirements anomalies, produce `product-requirement/<epic>/EPIC.md` + `US-*.md` (SDD-aligned, Given-When-Then)
3. `/application-architect` → reads the SDD docs, decides storage/auth/LLM flow/API shape
4. `/frontend-designer` → reads epic for persona/journey context, produces design spec
5. `/backend-code-generator` → reads stories for acceptance criteria, builds the API
6. delegate to `api-contract-syncer` agent → generate TS types from OpenAPI
7. `/frontend-code-generator` → reads stories + design spec, builds the UI
8. `/pr-review-backend` and `/pr-review-frontend` before merge

**First deployment / infra setup:**
1. `/devops-engineer` → dialogue on traffic, budget, compliance → host shortlist with cost/complexity/scale/lock-in scoring → recommendation
2. Delegates to `cost-calculator` agent → monthly projection (baseline / 2× / 10× sensitivity) saved under `docs/cost/`
3. Delegates to `deployment-config-writer` agent → Dockerfiles, platform manifests (fly.toml / render.yaml / etc.), GitHub Actions CI, runbook under `docs/deploy/`
4. User executes the runbook: accounts, secrets, DNS, first deploy

**Adding an LLM endpoint:**
1. `/business-analyst` to document the story if not already in `product-requirement/`
2. `/backend-code-generator` for the handler & schema
3. Delegate to `openrouter-integration` agent for the client changes
4. Delegate to `pytest-engineer` agent for retry/fallback backend tests
5. `/pr-review-backend`

**Touching an unfamiliar module:**
1. `/code-explorer` to build a mental model or trace a specific flow
2. Then the appropriate generator skill

## Design principles

- **PM owns strategy; BA owns requirements.** PM produces a product brief (persona, outcome, one-line feature list). BA translates it into SDD-aligned specs (Given-When-Then, NFRs with numbers, traceability). Neither does the other's job.
- **Skills are workflows.** They own the *how* of a task — the checklist, the output format, the don'ts.
- **Agents are specialists.** They own a *domain* and keep that work out of the main context.
- **Spec-driven by default.** Every feature originates from `product-requirement/<epic>/`. Downstream agents (architect, engineers, tester) read these directly — no "ask the PM" loop.
- **Anomaly detection at two levels.** PM catches strategic anomalies (persona↔feature, scope drift). BA catches requirements anomalies (ambiguity, contradictions, missing NFRs, untestable criteria). Both flag inline — never banked for the end.
- **The code-generator skills write files, not chat dumps.** The designer and architect skills produce specs and decisions, not code. The review skills produce prioritized findings, not rewrites.

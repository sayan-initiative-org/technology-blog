---
name: api-contract
description: Contract-first API rules between the FastAPI backend and the Next.js frontend - REST conventions, error format, pagination, versioning and generating the typed TypeScript client from OpenAPI. Use when adding or changing any endpoint or consuming the API from the web app.
---
# API contract (FastAPI → OpenAPI → TypeScript client)

## Flow
1. Define/modify Pydantic schemas and the route signature (with `response_model`, `status_code`, `summary`, `tags`,
   documented `responses={404: {...}}`).
2. `make client` → writes `packages/api-client/openapi.json` and regenerates `packages/api-client/src/generated/`
   (e.g. with `openapi-typescript` + `openapi-fetch`). Generated files are never edited by hand (hook-enforced).
3. Web code imports the client: `import { api } from "@repo/api-client"`.
4. CI fails if `openapi.json` is stale (`make client && git diff --exit-code packages/api-client`).

## Conventions
- Paths (all mounted under `/api`): `/api/v1/<plural-resource>`, `/api/v1/<resource>/{id}/<sub-resource>`;
  actions as sub-resources (`POST /api/v1/invites/{id}/resend`).
- Methods: GET (safe), POST (create, 201 + Location), PATCH (partial update), DELETE (204). PUT only for full replace.
- JSON fields `snake_case` in the API; the generated client keeps them as-is (no ad-hoc mapping).
- Errors (all non-2xx): `{"code": "invite_expired", "message": "Human readable", "details": {...}}`;
  400 validation, 401 unauthenticated, 403 forbidden, 404 not found (also for objects the user may not see),
  409 conflict, 422 schema validation, 429 rate limited.
- Pagination: cursor-based `?limit=50&cursor=…` → `{"items": [...], "next_cursor": "…" | null}`; max limit 200.
- Idempotency: POSTs that create money/messages accept `Idempotency-Key` header.
- Breaking changes: never in place. Add a new field/endpoint, migrate clients, then remove in a later release
  (or a new `/v2` path). Mark deprecated operations with `deprecated=True`.
- Times are UTC ISO-8601 strings; IDs are UUIDs (strings).

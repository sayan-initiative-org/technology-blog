# Tech spec: <Feature name>

| Field | Value |
|---|---|
| Issue / PRD | #<n> / docs/prd/<n>-<slug>.md |
| Status | Draft / In review / Approved / Implemented |
| Author | @<handle> (solution-architect agent) |
| Feature flag | `ff_<name>` (default OFF) |

## 1. Summary
What we build and the shape of the solution in one paragraph.

## 2. AC traceability
| AC | Component(s) | Test level | Test location |
|---|---|---|---|
| AC-1 | api: POST /api/v1/… ; web: … | integration + e2e | apps/api/tests/… ; apps/web/e2e/… |

## 3. API contract
| Method | Path | Auth / permission | Request | Response | Errors |
|---|---|---|---|---|---|

Pydantic schema sketches:
```python
class XCreate(BaseModel): ...
class XRead(BaseModel): ...
```

## 4. Data model and migrations
Tables/columns/indexes, constraints. Migration plan: expand (this release) → backfill → contract (later release).

## 5. Frontend
Routes, components, state, loading/empty/error handling, accessibility notes. Prototype screens being promoted.

## 6. Cross-cutting
- Security: authz per endpoint (object-level), validation, PII, rate limits
- Performance: expected load, query plans, caching
- Observability: logs, metrics, traces, alerts, dashboard
- Config: new env vars (name, default, secret?) and Helm values

## 7. Rollout and rollback
Flag plan per environment, migration order, backward compatibility, rollback steps.

## 8. Alternatives considered

## 9. Risks and open questions

## 10. Tasks
| # | Sub-issue | Scope | ACs | Depends on |
|---|---|---|---|---|

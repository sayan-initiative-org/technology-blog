---
name: fastapi-backend
description: Implementation patterns for the FastAPI backend in apps/api - project layout, routes/services/repositories layering, async SQLAlchemy 2, dependency injection, settings, error handling, logging and tests. Use when writing or reviewing Python backend code.
---
# FastAPI backend patterns

## Layout
```
apps/api/app/
  main.py              # app factory, routers, exception handlers, api_router mounted at prefix /api; /api/healthz /api/readyz
  core/config.py       # Settings(BaseSettings) — env only
  core/db.py           # async engine, async_sessionmaker, get_session dependency
  core/errors.py       # DomainError subclasses + handler → {"code","message"}
  core/security.py     # current_user dependency, permission checks
  api/routes/<feature>.py
  schemas/<feature>.py
  services/<feature>.py
  repositories/<feature>.py
  models/<feature>.py  # SQLAlchemy ORM models
apps/api/tests/{unit,integration}/
apps/api/alembic/versions/
```

## Route → service → repository
```python
# api/routes/invites.py
router = APIRouter(prefix="/v1/invites", tags=["invites"])  # served as /api/v1/invites

@router.post("", response_model=InviteRead, status_code=201, summary="Invite a user")
async def create_invite(body: InviteCreate, svc: InviteService = Depends(get_invite_service),
                        user: User = Depends(current_user)) -> InviteRead:
    return await svc.create(body, actor=user)

# services/invites.py — business rules, no FastAPI imports
class InviteService:
    def __init__(self, repo: InviteRepository) -> None: self.repo = repo
    async def create(self, data: InviteCreate, actor: User) -> InviteRead:
        if not actor.can("invite:create"): raise Forbidden("invite_forbidden", "You cannot invite users")
        if await self.repo.exists_pending(data.email): raise Conflict("invite_exists", "Invite already pending")
        return InviteRead.model_validate(await self.repo.add(data, actor.org_id))
```

## Rules
- One `AsyncSession` per request via dependency; commit in the service (unit of work), never in repositories.
- Repositories always filter by tenant/org — object-level authorization is enforced in queries, not after.
- Use `select()` 2.0 style; eager-load relationships you return (`selectinload`) to avoid N+1.
- Structured JSON logs (`structlog`) with `request_id`; never log tokens, passwords or full PII.
- Time: `datetime.now(UTC)`; never naive datetimes.
- Background work: idempotent tasks; long work goes to a worker, not the request.

## Testing
- `tests/unit`: services with fake repositories (fast, no DB).
- `tests/integration`: `httpx.AsyncClient(transport=ASGITransport(app))` against real Postgres; each test in a
  transaction rolled back at the end; factories for data.
- Assert status code, body schema and side effects (DB row, emitted event). Name tests `test_ac<n>_<behavior>`.

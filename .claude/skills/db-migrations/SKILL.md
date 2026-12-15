---
name: db-migrations
description: Safe Postgres schema change rules with Alembic for zero-downtime Kubernetes deploys - expand/contract, reversible migrations, locking pitfalls, backfills and how migrations run in the Helm pre-upgrade job. Use when creating, reviewing or deploying a database migration.
---
# Database migrations (Alembic, Postgres)

## How migrations run
`make migration m="..."` creates a file; review it by hand. In Kubernetes, a Helm `pre-install,pre-upgrade` Job runs
`alembic upgrade head` with the NEW image before new pods start — so **old pods run against the new schema**.
Every migration must therefore be compatible with the currently deployed code.

## Expand → migrate → contract
| Change | Release N (expand) | Release N+1 | Release N+2 (contract) |
|---|---|---|---|
| Add column | add NULLable or with server default | code writes/reads it | add NOT NULL if needed |
| Rename column | add new column, dual-write | backfill, read new | drop old |
| Drop column | stop reading/writing in code | — | drop column |
| Change type | new column + dual-write | backfill + switch reads | drop old |

## Rules
- Never edit an applied migration (hook-enforced). Write a new one.
- Every migration has a working `downgrade()` unless it is a contract step (document why).
- Indexes on big tables: `op.create_index(..., postgresql_concurrently=True)` inside
  `with op.get_context().autocommit_block():`.
- Avoid long locks: no `ALTER TABLE ... SET NOT NULL` on large tables without a `CHECK ... NOT VALID` + `VALIDATE`
  pattern; set `lock_timeout` (e.g. `SET lock_timeout = '5s'`).
- Backfills of large tables run as a batched, idempotent job — not in the migration.
- Data-destroying steps (DROP/TRUNCATE) need a human approval in the PR and appear in the release notes.

## Review checklist
- [ ] Autogenerate output trimmed to intended changes  - [ ] Compatible with currently deployed code
- [ ] Downgrade tested locally (`alembic downgrade -1 && alembic upgrade head`) - [ ] Index created concurrently
- [ ] Integration tests run against the migrated schema

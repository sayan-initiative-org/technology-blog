"""convert all datetime columns to TIMESTAMPTZ

Revision ID: 0003_timestamptz
Revises: 0002_postgres_fts
Create Date: 2026-05-06

"""
from __future__ import annotations

from alembic import op

revision = "0003_timestamptz"
down_revision = "0002_postgres_fts"
branch_labels = None
depends_on = None

_alters = [
    ("quarters",           "created_at"),
    ("articles",           "published_at"),
    ("articles",           "deleted_at"),
    ("articles",           "created_at"),
    ("articles",           "updated_at"),
    ("comments",           "created_at"),
    ("comment_audit_log",  "performed_at"),
    ("reactions",          "created_at"),
    ("users",              "created_at"),
]


def upgrade() -> None:
    for table, col in _alters:
        op.execute(
            f"ALTER TABLE {table} "
            f"ALTER COLUMN {col} TYPE TIMESTAMPTZ "
            f"USING {col} AT TIME ZONE 'UTC'"
        )


def downgrade() -> None:
    for table, col in _alters:
        op.execute(
            f"ALTER TABLE {table} "
            f"ALTER COLUMN {col} TYPE TIMESTAMP WITHOUT TIME ZONE "
            f"USING {col} AT TIME ZONE 'UTC'"
        )

"""add GIN index for postgres full-text search

Revision ID: 0002_postgres_fts
Revises: 0001_initial_uuid
Create Date: 2026-05-06

"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_postgres_fts"
down_revision = "0001_initial_uuid"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE INDEX IF NOT EXISTS ix_articles_fts
        ON articles
        USING GIN (to_tsvector('english', title || ' ' || COALESCE(summary, '')))
        """
    )


def downgrade() -> None:
    op.drop_index("ix_articles_fts", table_name="articles")

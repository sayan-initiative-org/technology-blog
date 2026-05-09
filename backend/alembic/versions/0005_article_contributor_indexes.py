"""article contributor indexes

Adds database indexes required by US-009 and US-011:
- ix_articles_author_id_status — covers contributor list + active-submission cap query
- ix_articles_author_id_updated_at — covers contributor list ORDER BY updated_at DESC
- ix_articles_status — covers super-admin submission queue filter

Revision ID: 0005_article_contributor_indexes
Revises: 0004_contributor_onboarding
Create Date: 2026-05-09

"""
from __future__ import annotations

from alembic import op

revision = "0005_article_contributor_indexes"
down_revision = "0004_contributor_onboarding"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_articles_author_id_status",
        "articles",
        ["author_id", "status"],
    )
    op.create_index(
        "ix_articles_author_id_updated_at",
        "articles",
        ["author_id", "updated_at"],
    )
    op.create_index(
        "ix_articles_status",
        "articles",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index("ix_articles_status", table_name="articles")
    op.drop_index("ix_articles_author_id_updated_at", table_name="articles")
    op.drop_index("ix_articles_author_id_status", table_name="articles")

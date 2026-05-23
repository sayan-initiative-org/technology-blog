"""add token_version to users

TOKEN_VERSION: integer counter incremented on password change to invalidate
stale JWTs. Remove this migration and the column when migrating to an IDP
(e.g. Auth0, Cognito) that manages session invalidation natively.

Revision ID: 0006_token_version
Revises: 0005_article_contributor_indexes
Create Date: 2026-05-23

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0006_token_version"
down_revision = "0005_article_contributor_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "token_version",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "token_version")

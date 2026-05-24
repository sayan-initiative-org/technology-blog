"""add site_config table and reactions windowed-query index

Revision ID: 0007_site_config_and_reactions_index
Revises: 0006_token_version
Create Date: 2026-05-24

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0007_site_config"
down_revision = "0006_token_version"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "site_config",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("domain", sa.String(64), nullable=False, unique=True),
        sa.Column("homepage_threshold", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("homepage_window_days", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("homepage_max_articles", sa.Integer(), nullable=False, server_default="6"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_site_config_domain", "site_config", ["domain"], unique=True)
    op.create_index(
        "ix_reactions_article_id_created_at",
        "reactions",
        ["article_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_reactions_article_id_created_at", table_name="reactions")
    op.drop_index("ix_site_config_domain", table_name="site_config")
    op.drop_table("site_config")

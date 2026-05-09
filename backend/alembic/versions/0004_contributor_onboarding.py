"""contributor onboarding schema additions

Adds:
- users.must_change_password (BOOLEAN)
- users.temp_password_expires_at (TIMESTAMPTZ)
- articles.author_id (VARCHAR FK -> users.id, ON DELETE SET NULL)
- articles.revision_notes (TEXT)
- contributor_applications table

Revision ID: 0004_contributor_onboarding
Revises: 0003_timestamptz
Create Date: 2026-05-09

"""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision = "0004_contributor_onboarding"
down_revision = "0003_timestamptz"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── users: contributor fields ─────────────────────────────────────────────
    op.add_column(
        "users",
        sa.Column("must_change_password", sa.Boolean(), nullable=False, server_default="false"),
    )
    op.add_column(
        "users",
        sa.Column("temp_password_expires_at", sa.DateTime(timezone=True), nullable=True),
    )

    # ── articles: contributor fields ──────────────────────────────────────────
    op.add_column(
        "articles",
        sa.Column("author_id", sa.String(36), nullable=True),
    )
    op.create_foreign_key(
        "fk_articles_author_id",
        "articles",
        "users",
        ["author_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.add_column(
        "articles",
        sa.Column("revision_notes", sa.Text(), nullable=True),
    )

    # ── contributor_applications table ────────────────────────────────────────
    op.create_table(
        "contributor_applications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("bio", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("links", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("sample_url", sa.String(500), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_contributor_applications_email", "contributor_applications", ["email"])


def downgrade() -> None:
    op.drop_index("ix_contributor_applications_email", table_name="contributor_applications")
    op.drop_table("contributor_applications")

    op.drop_constraint("fk_articles_author_id", "articles", type_="foreignkey")
    op.drop_column("articles", "revision_notes")
    op.drop_column("articles", "author_id")

    op.drop_column("users", "temp_password_expires_at")
    op.drop_column("users", "must_change_password")

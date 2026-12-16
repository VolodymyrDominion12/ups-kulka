"""social publishing & integrations management (specs/022-social-integrations)

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-16

integrations_channels: admin-configurable external channels (Instagram, Facebook, TikTok,
Telegram, Webhook) with secrets encrypted at rest (ADR 0005).
integrations_publications: audit log & retry history for social cross-posts.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PROVIDERS_SQL = "provider IN ('instagram', 'facebook', 'tiktok', 'telegram', 'webhook')"


def upgrade() -> None:
    op.create_table(
        "integrations_channels",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False),
        sa.Column("auto_select", sa.Boolean(), nullable=False),
        sa.Column("dry_run", sa.Boolean(), nullable=False),
        sa.Column("caption_template", sa.Text(), nullable=False),
        sa.Column("config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("encrypted_secret", sa.Text(), nullable=True),
        sa.Column("secret_hint", sa.String(length=32), nullable=False),
        sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_ok", sa.Boolean(), nullable=True),
        sa.Column("last_test_message", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _PROVIDERS_SQL,
            name=op.f("ck_integrations_channels_provider_valid"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_integrations_channels")),
    )
    op.create_index(
        "ix_integrations_channels_enabled_created",
        "integrations_channels",
        ["is_enabled", "created_at", "id"],
    )
    op.create_index(
        "ix_integrations_channels_provider",
        "integrations_channels",
        ["provider"],
    )

    op.create_table(
        "integrations_publications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("integration_id", sa.Uuid(), nullable=True),
        sa.Column("integration_name", sa.String(length=120), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("source_type", sa.String(length=16), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("source_title", sa.String(length=200), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("caption", sa.Text(), nullable=False),
        sa.Column("image_urls", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("external_id", sa.String(length=255), nullable=False),
        sa.Column("external_url", sa.String(length=500), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _PROVIDERS_SQL,
            name=op.f("ck_integrations_publications_pub_provider_valid"),
        ),
        sa.CheckConstraint(
            "source_type IN ('product', 'work')",
            name=op.f("ck_integrations_publications_pub_source_type_valid"),
        ),
        sa.CheckConstraint(
            "status IN ('published', 'failed', 'dry_run')",
            name=op.f("ck_integrations_publications_pub_status_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["integration_id"],
            ["integrations_channels.id"],
            name=op.f("fk_integrations_publications_integration_id_integrations_channels"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_integrations_publications")),
    )
    op.create_index(
        "ix_integrations_publications_integration_id",
        "integrations_publications",
        ["integration_id"],
    )
    op.create_index(
        "ix_integrations_publications_source",
        "integrations_publications",
        ["source_type", "source_id", "created_at"],
    )
    op.create_index(
        "ix_integrations_publications_created",
        "integrations_publications",
        ["created_at", "id"],
    )


def downgrade() -> None:
    op.drop_index("ix_integrations_publications_created", table_name="integrations_publications")
    op.drop_index("ix_integrations_publications_source", table_name="integrations_publications")
    op.drop_index(
        "ix_integrations_publications_integration_id", table_name="integrations_publications"
    )
    op.drop_table("integrations_publications")
    op.drop_index("ix_integrations_channels_provider", table_name="integrations_channels")
    op.drop_index("ix_integrations_channels_enabled_created", table_name="integrations_channels")
    op.drop_table("integrations_channels")

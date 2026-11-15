"""home slider slides (specs/018-home-slider)

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-15

banners_slides: evergreen slides of the home slider, ordered by position.
ix_banners_slides_active_position serves the storefront (WHERE is_active ORDER BY position),
ix_banners_slides_position the admin list. Photos live in the media module (no FK).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "banners_slides",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("eyebrow", sa.String(length=40), nullable=False),
        sa.Column("headline", sa.String(length=120), nullable=False),
        sa.Column("subtitle", sa.String(length=300), nullable=False),
        sa.Column("cta_label", sa.String(length=40), nullable=False),
        sa.Column("cta_url", sa.String(length=255), nullable=False),
        sa.Column("media_id", sa.Uuid(), nullable=False),
        sa.Column("media_mobile_id", sa.Uuid(), nullable=True),
        sa.Column("image_alt", sa.String(length=255), nullable=False),
        sa.Column("tone", sa.String(length=20), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "tone IN ('blush', 'lavender', 'peach', 'sky', 'cream')",
            name=op.f("ck_banners_slides_tone_valid"),
        ),
        sa.CheckConstraint("position >= 0", name=op.f("ck_banners_slides_position_valid")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_banners_slides")),
    )
    op.create_index(
        "ix_banners_slides_active_position", "banners_slides", ["is_active", "position"]
    )
    op.create_index("ix_banners_slides_position", "banners_slides", ["position"])


def downgrade() -> None:
    op.drop_index("ix_banners_slides_position", table_name="banners_slides")
    op.drop_index("ix_banners_slides_active_position", table_name="banners_slides")
    op.drop_table("banners_slides")

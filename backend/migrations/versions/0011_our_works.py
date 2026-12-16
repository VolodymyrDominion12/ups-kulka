"""our works portfolio (specs/021-our-works)

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-16

works_items, works_media, works_products: real portfolio works linked to catalog products.
Cross-module references (media_id, product_id) intentionally carry no foreign keys.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "works_items",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=140), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_works_items")),
        sa.UniqueConstraint("slug", name=op.f("uq_works_items_slug")),
    )
    op.create_index(
        "ix_works_items_active_created",
        "works_items",
        ["is_active", "created_at", "id"],
    )
    op.create_index("ix_works_items_created", "works_items", ["created_at", "id"])

    op.create_table(
        "works_media",
        sa.Column("work_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("media_id", sa.Uuid(), nullable=False),
        sa.Column("url_prefix", sa.String(length=255), nullable=False),
        sa.Column("blur_data_url", sa.Text(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "position >= 0", name=op.f("ck_works_media_work_media_position_non_negative")
        ),
        sa.CheckConstraint(
            "width > 0 AND height > 0",
            name=op.f("ck_works_media_work_media_dimensions_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["work_id"],
            ["works_items.id"],
            name=op.f("fk_works_media_work_id_works_items"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("work_id", "position", name=op.f("pk_works_media")),
    )
    op.create_index("ix_works_media_media_id", "works_media", ["media_id"])

    op.create_table(
        "works_products",
        sa.Column("work_id", sa.Uuid(), nullable=False),
        sa.Column("product_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "position >= 0",
            name=op.f("ck_works_products_work_product_position_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["work_id"],
            ["works_items.id"],
            name=op.f("fk_works_products_work_id_works_items"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("work_id", "product_id", name=op.f("pk_works_products")),
    )
    op.create_index("ix_works_products_product_id", "works_products", ["product_id", "work_id"])


def downgrade() -> None:
    op.drop_index("ix_works_products_product_id", table_name="works_products")
    op.drop_table("works_products")
    op.drop_index("ix_works_media_media_id", table_name="works_media")
    op.drop_table("works_media")
    op.drop_index("ix_works_items_created", table_name="works_items")
    op.drop_index("ix_works_items_active_created", table_name="works_items")
    op.drop_table("works_items")

"""ORM tables of the works module (specs/021-our-works/plan.md).

Rules (AGENTS.md §5):
- every foreign key has an index;
- relationships use lazy="raise", load explicitly with selectinload().
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ups_kulka.shared.infrastructure.db import Base


class WorkMediaRow(Base):
    __tablename__ = "works_media"
    __table_args__ = (
        CheckConstraint("position >= 0", name="work_media_position_non_negative"),
        CheckConstraint("width > 0 AND height > 0", name="work_media_dimensions_positive"),
        # Composite PK (work_id, position) indexes FK work_id.
        Index("ix_works_media_media_id", "media_id"),
    )

    work_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("works_items.id", ondelete="CASCADE"),
        primary_key=True,
    )
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Cross-module reference to media_assets (no FK across modules).
    media_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    url_prefix: Mapped[str] = mapped_column(String(255))
    blur_data_url: Mapped[str] = mapped_column(Text)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)


class WorkProductRow(Base):
    __tablename__ = "works_products"
    __table_args__ = (
        CheckConstraint("position >= 0", name="work_product_position_non_negative"),
        # Composite PK (work_id, product_id) indexes FK work_id.
        Index("ix_works_products_product_id", "product_id", "work_id"),
    )

    work_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("works_items.id", ondelete="CASCADE"),
        primary_key=True,
    )
    # Cross-module reference to catalog_products (no FK across modules).
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    position: Mapped[int] = mapped_column(Integer, default=0)


class WorkRow(Base):
    __tablename__ = "works_items"
    __table_args__ = (
        Index("ix_works_items_active_created", "is_active", "created_at", "id"),
        Index("ix_works_items_created", "created_at", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True)
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    media: Mapped[list[WorkMediaRow]] = relationship(
        lazy="raise",
        order_by=WorkMediaRow.position,
        cascade="all, delete-orphan",
    )
    product_links: Mapped[list[WorkProductRow]] = relationship(
        lazy="raise",
        order_by=WorkProductRow.position,
        cascade="all, delete-orphan",
    )

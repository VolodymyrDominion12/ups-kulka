"""ORM table of the customer_events module (specs/019-customer-holidays/plan.md)."""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from ups_kulka.shared.infrastructure.db import Base


def _trgm(name: str, column: str) -> Index:
    return Index(name, column, postgresql_using="gin", postgresql_ops={column: "gin_trgm_ops"})


class CustomerEventRow(Base):
    __tablename__ = "customer_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('birthday_child', 'birthday_adult', 'holiday', 'other')",
            name="event_type_valid",
        ),
        CheckConstraint("event_month BETWEEN 1 AND 12", name="event_month_valid"),
        CheckConstraint("event_day BETWEEN 1 AND 31", name="event_day_valid"),
        CheckConstraint("reminder_days IN (3, 7, 14, 30)", name="reminder_days_valid"),
        CheckConstraint(
            "source_order_total_kopecks IS NULL OR source_order_total_kopecks >= 0",
            name="source_order_total_valid",
        ),
        CheckConstraint(
            "last_action IS NULL OR last_action IN ('contacted', 'ordered', 'skipped')",
            name="last_action_valid",
        ),
        Index("ix_customer_events_phone_date", "customer_phone", "event_date"),
        Index("ix_customer_events_event_date", "event_date"),
        Index("ix_customer_events_recurring", "repeats_yearly", "event_month", "event_day"),
        Index("ix_customer_events_type_date", "event_type", "event_date"),
        Index("ix_customer_events_source_order", "source_order_id"),
        _trgm("ix_customer_events_name_trgm", "customer_name"),
        _trgm("ix_customer_events_title_trgm", "title"),
        _trgm("ix_customer_events_phone_trgm", "customer_phone"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(120))
    customer_phone: Mapped[str] = mapped_column(String(13))
    event_type: Mapped[str] = mapped_column(String(24))
    title: Mapped[str] = mapped_column(String(160))
    event_date: Mapped[date] = mapped_column(Date)
    event_month: Mapped[int] = mapped_column(SmallInteger)
    event_day: Mapped[int] = mapped_column(SmallInteger)
    repeats_yearly: Mapped[bool] = mapped_column(Boolean, default=True)
    reminder_days: Mapped[int] = mapped_column(SmallInteger, default=7)
    note: Mapped[str] = mapped_column(Text, default="")
    consent_confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Snapshot of the source order; no FK — orders belong to another module.
    source_order_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    source_order_number: Mapped[int | None] = mapped_column(Integer)
    source_order_total_kopecks: Mapped[int | None] = mapped_column(Integer)
    source_items_summary: Mapped[str] = mapped_column(String(500), default="")
    last_action: Mapped[str | None] = mapped_column(String(16))
    last_action_for: Mapped[date | None] = mapped_column(Date)
    last_action_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

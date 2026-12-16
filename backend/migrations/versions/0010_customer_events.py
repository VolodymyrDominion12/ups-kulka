"""customer holiday calendar (specs/019-customer-holidays)

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-15

customer_events: explicit holidays of customers (birthdays, other occasions).
The source order is a snapshot (number, total, items) with no FK: orders belong to another
module. Indexes serve the upcoming radar (event_date for one-off events, recurring for
yearly ones), filters (type, month, source order) and trigram search by name, title, phone.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TRGM = (
    ("ix_customer_events_name_trgm", "customer_name"),
    ("ix_customer_events_title_trgm", "title"),
    ("ix_customer_events_phone_trgm", "customer_phone"),
)
_BTREE = (
    ("ix_customer_events_phone_date", ["customer_phone", "event_date"]),
    ("ix_customer_events_event_date", ["event_date"]),
    ("ix_customer_events_recurring", ["repeats_yearly", "event_month", "event_day"]),
    ("ix_customer_events_type_date", ["event_type", "event_date"]),
    ("ix_customer_events_source_order", ["source_order_id"]),
)


def upgrade() -> None:
    op.create_table(
        "customer_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("customer_name", sa.String(length=120), nullable=False),
        sa.Column("customer_phone", sa.String(length=13), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("event_month", sa.SmallInteger(), nullable=False),
        sa.Column("event_day", sa.SmallInteger(), nullable=False),
        sa.Column("repeats_yearly", sa.Boolean(), nullable=False),
        sa.Column("reminder_days", sa.SmallInteger(), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("consent_confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_order_id", sa.Uuid(), nullable=True),
        sa.Column("source_order_number", sa.Integer(), nullable=True),
        sa.Column("source_order_total_kopecks", sa.Integer(), nullable=True),
        sa.Column("source_items_summary", sa.String(length=500), nullable=False),
        sa.Column("last_action", sa.String(length=16), nullable=True),
        sa.Column("last_action_for", sa.Date(), nullable=True),
        sa.Column("last_action_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('birthday_child', 'birthday_adult', 'holiday', 'other')",
            name=op.f("ck_customer_events_event_type_valid"),
        ),
        sa.CheckConstraint(
            "event_month BETWEEN 1 AND 12", name=op.f("ck_customer_events_event_month_valid")
        ),
        sa.CheckConstraint(
            "event_day BETWEEN 1 AND 31", name=op.f("ck_customer_events_event_day_valid")
        ),
        sa.CheckConstraint(
            "reminder_days IN (3, 7, 14, 30)", name=op.f("ck_customer_events_reminder_days_valid")
        ),
        sa.CheckConstraint(
            "source_order_total_kopecks IS NULL OR source_order_total_kopecks >= 0",
            name=op.f("ck_customer_events_source_order_total_valid"),
        ),
        sa.CheckConstraint(
            "last_action IS NULL OR last_action IN ('contacted', 'ordered', 'skipped')",
            name=op.f("ck_customer_events_last_action_valid"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customer_events")),
    )
    for name, columns in _BTREE:
        op.create_index(name, "customer_events", columns)
    # pg_trgm is created by 0005.
    for name, column in _TRGM:
        op.create_index(
            name,
            "customer_events",
            [column],
            postgresql_using="gin",
            postgresql_ops={column: "gin_trgm_ops"},
        )


def downgrade() -> None:
    for name, _ in (*_TRGM, *_BTREE):
        op.drop_index(name, table_name="customer_events")
    op.drop_table("customer_events")

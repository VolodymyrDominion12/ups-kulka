"""Customer holiday calendar (specs/019-customer-holidays)."""

import uuid
from dataclasses import dataclass, fields, replace
from datetime import date, datetime
from enum import StrEnum
from typing import Any

from ups_kulka.modules.customer_events.domain.errors import (
    ConsentRequired,
    InvalidCustomerEvent,
    InvalidReminderDays,
)
from ups_kulka.shared.domain.phone import PhoneNumber

MAX_NAME_LENGTH = 120
MAX_TITLE_LENGTH = 160
MAX_NOTE_LENGTH = 1000
MAX_ITEMS_SUMMARY_LENGTH = 500
REMINDER_DAYS = frozenset({3, 7, 14, 30})
DEFAULT_REMINDER_DAYS = 7


class EventType(StrEnum):
    BIRTHDAY_CHILD = "birthday_child"
    BIRTHDAY_ADULT = "birthday_adult"
    HOLIDAY = "holiday"
    OTHER = "other"


class EventAction(StrEnum):
    NEW = "new"
    CONTACTED = "contacted"
    ORDERED = "ordered"
    SKIPPED = "skipped"


def _on_year(event_date: date, year: int) -> date:
    """The same month/day in ``year``; 29 February becomes 28 February in a common year."""
    try:
        return event_date.replace(year=year)
    except ValueError:
        return date(year, 2, 28)


def next_occurrence(event_date: date, *, repeats_yearly: bool, today: date) -> date | None:
    """The nearest date (today included) the event happens on; ``None`` for a past one-off."""
    if not repeats_yearly:
        return event_date if event_date >= today else None
    this_year = _on_year(event_date, today.year)
    return this_year if this_year >= today else _on_year(event_date, today.year + 1)


def is_due(days_until: int, reminder_days: int) -> bool:
    return 0 <= days_until <= reminder_days


@dataclass(frozen=True, slots=True)
class CustomerEvent:
    id: uuid.UUID
    customer_name: str
    customer_phone: PhoneNumber
    event_type: EventType
    title: str
    event_date: date
    repeats_yearly: bool
    reminder_days: int
    note: str
    consent_confirmed_at: datetime | None
    source_order_id: uuid.UUID | None
    source_order_number: int | None
    source_order_total_kopecks: int | None
    source_items_summary: str
    last_action: EventAction | None
    last_action_for: date | None
    last_action_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @property
    def event_month(self) -> int:
        return self.event_date.month

    @property
    def event_day(self) -> int:
        return self.event_date.day

    @classmethod
    def create(
        cls,
        *,
        customer_name: str,
        customer_phone: str,
        event_type: EventType,
        title: str,
        event_date: date,
        now: datetime,
        repeats_yearly: bool = True,
        reminder_days: int = DEFAULT_REMINDER_DAYS,
        note: str = "",
        consent_confirmed: bool = False,
        source_order_id: uuid.UUID | None = None,
        source_order_number: int | None = None,
        source_order_total_kopecks: int | None = None,
        source_items_summary: str = "",
        event_id: uuid.UUID | None = None,
    ) -> "CustomerEvent":
        return cls._build(
            event_id=event_id or uuid.uuid4(),
            customer_name=customer_name,
            customer_phone=PhoneNumber.parse(customer_phone),
            event_type=event_type,
            title=title,
            event_date=event_date,
            repeats_yearly=repeats_yearly,
            reminder_days=reminder_days,
            note=note,
            consent_confirmed_at=now if consent_confirmed else None,
            source_order_id=source_order_id,
            source_order_number=source_order_number,
            source_order_total_kopecks=source_order_total_kopecks,
            source_items_summary=source_items_summary,
            last_action=None,
            last_action_for=None,
            last_action_at=None,
            created_at=now,
            updated_at=now,
        )

    @classmethod
    def _build(cls, *, event_id: uuid.UUID, **values: Any) -> "CustomerEvent":
        # Any: heterogeneous field values; each one is checked below.
        name = str(values["customer_name"]).strip()
        title = str(values["title"]).strip()
        note = str(values["note"]).strip()
        if not name or len(name) > MAX_NAME_LENGTH:
            raise InvalidCustomerEvent("Вкажіть імʼя клієнта (до 120 символів)")
        if not title or len(title) > MAX_TITLE_LENGTH:
            raise InvalidCustomerEvent("Вкажіть назву свята (до 160 символів)")
        if len(note) > MAX_NOTE_LENGTH:
            raise InvalidCustomerEvent("Нотатка занадто довга (до 1000 символів)")
        if values["reminder_days"] not in REMINDER_DAYS:
            raise InvalidReminderDays
        total = values["source_order_total_kopecks"]
        if total is not None and total < 0:
            raise InvalidCustomerEvent("Сума замовлення не може бути відʼємною")
        event_type = EventType(values["event_type"])
        if event_type is EventType.BIRTHDAY_CHILD and values["consent_confirmed_at"] is None:
            raise ConsentRequired
        summary = str(values["source_items_summary"]).strip()[:MAX_ITEMS_SUMMARY_LENGTH]
        values.update(
            customer_name=name,
            title=title,
            note=note,
            event_type=event_type,
            source_items_summary=summary,
        )
        return cls(id=event_id, **values)

    def update(
        self, *, now: datetime, consent_confirmed: bool = False, **changes: Any
    ) -> "CustomerEvent":
        """A copy with ``changes`` applied and validated like ``create``.

        Any: heterogeneous field values, validated in ``_build``.
        """
        editable = {
            f.name: getattr(self, f.name)
            for f in fields(self)
            if f.name not in {"id", "created_at", "updated_at"}
        }
        unknown = set(changes) - set(editable)
        if unknown:
            raise ValueError(f"Unknown customer event fields: {sorted(unknown)}")
        if "customer_phone" in changes:
            changes["customer_phone"] = PhoneNumber.parse(str(changes["customer_phone"]))
        editable.update(changes)
        if consent_confirmed and editable["consent_confirmed_at"] is None:
            editable["consent_confirmed_at"] = now
        editable.update(created_at=self.created_at, updated_at=now)
        return CustomerEvent._build(event_id=self.id, **editable)

    def record_action(
        self, action: EventAction, *, occurrence_date: date | None, now: datetime
    ) -> "CustomerEvent":
        """Marks the result for one occurrence; ``NEW`` clears the mark."""
        if action is EventAction.NEW:
            return replace(
                self, last_action=None, last_action_for=None, last_action_at=None, updated_at=now
            )
        return replace(
            self,
            last_action=action,
            last_action_for=occurrence_date,
            last_action_at=now,
            updated_at=now,
        )

    def occurrence_status(self, occurrence: date | None) -> EventAction:
        """Status of the given occurrence; a mark made for another year does not count.

        For a past one-off event (``occurrence is None``) the last mark is the status.
        """
        if self.last_action is None:
            return EventAction.NEW
        if occurrence is None or self.last_action_for == occurrence:
            return self.last_action
        return EventAction.NEW

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime

from ups_kulka.modules.customer_events.domain.entities import (
    DEFAULT_REMINDER_DAYS,
    CustomerEvent,
    EventAction,
    is_due,
    next_occurrence,
)


@dataclass(frozen=True, slots=True)
class CreateCustomerEventCommand:
    customer_name: str
    customer_phone: str
    event_type: str
    title: str
    event_date: date
    repeats_yearly: bool = True
    reminder_days: int = DEFAULT_REMINDER_DAYS
    note: str = ""
    consent_confirmed: bool = False
    source_order_id: uuid.UUID | None = None
    source_order_number: int | None = None
    source_order_total_kopecks: int | None = None
    source_items_summary: str = ""
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateCustomerEventCommand:
    event_id: uuid.UUID
    # object: heterogeneous field values; the domain validates each one.
    changes: Mapping[str, object] = field(default_factory=dict)
    consent_confirmed: bool = False
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class DeleteCustomerEventCommand:
    event_id: uuid.UUID
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class RecordEventActionCommand:
    event_id: uuid.UUID
    action: str
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class CustomerEventFilters:
    q: str | None = None
    event_type: str | None = None
    month: int | None = None
    source_order_id: uuid.UUID | None = None
    # Digits of ``q`` when it looks like part of a phone number (filled by the use case).
    q_digits: str | None = None


@dataclass(frozen=True, slots=True)
class ListCustomerEventsQuery:
    filters: CustomerEventFilters = CustomerEventFilters()
    limit: int = 20
    offset: int = 0
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class ListUpcomingEventsQuery:
    days: int = 30
    limit: int = 100
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class CustomerEventDTO:
    id: uuid.UUID
    customer_name: str
    customer_phone: str
    event_type: str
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
    next_occurrence: date | None
    days_until: int | None
    is_due: bool
    status: str
    last_action_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, event: CustomerEvent, *, today: date) -> "CustomerEventDTO":
        occurrence = next_occurrence(
            event.event_date, repeats_yearly=event.repeats_yearly, today=today
        )
        days_until = (occurrence - today).days if occurrence is not None else None
        status: EventAction = event.occurrence_status(occurrence)
        return cls(
            id=event.id,
            customer_name=event.customer_name,
            customer_phone=event.customer_phone.value,
            event_type=event.event_type.value,
            title=event.title,
            event_date=event.event_date,
            repeats_yearly=event.repeats_yearly,
            reminder_days=event.reminder_days,
            note=event.note,
            consent_confirmed_at=event.consent_confirmed_at,
            source_order_id=event.source_order_id,
            source_order_number=event.source_order_number,
            source_order_total_kopecks=event.source_order_total_kopecks,
            source_items_summary=event.source_items_summary,
            next_occurrence=occurrence,
            days_until=days_until,
            is_due=days_until is not None and is_due(days_until, event.reminder_days),
            status=status.value,
            last_action_at=event.last_action_at,
            created_at=event.created_at,
            updated_at=event.updated_at,
        )

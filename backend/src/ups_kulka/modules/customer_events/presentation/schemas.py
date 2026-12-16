"""HTTP schemas of the customer holiday calendar (specs/019-customer-holidays)."""

import uuid
from datetime import date
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from ups_kulka.modules.customer_events.application.dto import (
    CreateCustomerEventCommand,
    CustomerEventDTO,
    RecordEventActionCommand,
    UpdateCustomerEventCommand,
)
from ups_kulka.shared.application.pagination import Page

EventTypeName = Literal["birthday_child", "birthday_adult", "holiday", "other"]
EventStatusName = Literal["new", "contacted", "ordered", "skipped"]
ReminderDays = Literal[3, 7, 14, 30]


class CustomerEventOut(BaseModel):
    id: uuid.UUID
    customer_name: str
    customer_phone: str
    event_type: EventTypeName
    title: str
    event_date: date
    repeats_yearly: bool
    reminder_days: int
    note: str
    consent_confirmed_at: AwareDatetime | None
    source_order_id: uuid.UUID | None
    source_order_number: int | None
    source_order_total_kopecks: int | None
    source_items_summary: str
    next_occurrence: date | None
    days_until: int | None
    is_due: bool
    status: EventStatusName
    last_action_at: AwareDatetime | None
    created_at: AwareDatetime
    updated_at: AwareDatetime

    @classmethod
    def from_dto(cls, dto: CustomerEventDTO) -> "CustomerEventOut":
        return cls.model_validate(dto, from_attributes=True)


class CustomerEventPageOut(BaseModel):
    items: list[CustomerEventOut]
    total: int
    limit: int
    offset: int

    @classmethod
    def from_page(cls, page: Page[CustomerEventDTO]) -> "CustomerEventPageOut":
        return cls(
            items=[CustomerEventOut.from_dto(item) for item in page.items],
            total=page.total,
            limit=page.limit,
            offset=page.offset,
        )


class CustomerEventCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    customer_name: str = Field(max_length=120)
    customer_phone: str = Field(max_length=32)
    event_type: EventTypeName
    title: str = Field(max_length=160)
    event_date: date
    repeats_yearly: bool = True
    reminder_days: ReminderDays = 7
    note: str = Field(default="", max_length=1000)
    consent_confirmed: bool = False
    source_order_id: uuid.UUID | None = None
    source_order_number: int | None = Field(default=None, ge=1)
    source_order_total_kopecks: int | None = Field(default=None, ge=0)
    source_items_summary: str = Field(default="", max_length=2000)

    def to_command(self, auth_token: str | None) -> CreateCustomerEventCommand:
        return CreateCustomerEventCommand(**self.model_dump(), auth_token=auth_token)


class CustomerEventUpdateIn(BaseModel):
    """PATCH body: only the fields that are sent change."""

    model_config = ConfigDict(extra="forbid")

    customer_name: str | None = Field(default=None, max_length=120)
    customer_phone: str | None = Field(default=None, max_length=32)
    event_type: EventTypeName | None = None
    title: str | None = Field(default=None, max_length=160)
    event_date: date | None = None
    repeats_yearly: bool | None = None
    reminder_days: ReminderDays | None = None
    note: str | None = Field(default=None, max_length=1000)
    consent_confirmed: bool = False

    def to_command(self, event_id: uuid.UUID, auth_token: str | None) -> UpdateCustomerEventCommand:
        sent = self.model_dump(exclude_unset=True, exclude={"consent_confirmed"})
        changes = {key: value for key, value in sent.items() if value is not None}
        return UpdateCustomerEventCommand(
            event_id=event_id,
            changes=changes,
            consent_confirmed=self.consent_confirmed,
            auth_token=auth_token,
        )


class CustomerEventActionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # A plain string: an unknown action is a domain error (422 invalid_event_action).
    action: str = Field(max_length=16)

    def to_command(self, event_id: uuid.UUID, auth_token: str | None) -> RecordEventActionCommand:
        return RecordEventActionCommand(
            event_id=event_id, action=self.action, auth_token=auth_token
        )

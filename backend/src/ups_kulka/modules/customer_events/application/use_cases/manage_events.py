"""Customer holiday calendar for the admin (specs/019-customer-holidays)."""

import re
import uuid
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from ups_kulka.modules.customer_events.application.dto import (
    CreateCustomerEventCommand,
    CustomerEventDTO,
    CustomerEventFilters,
    DeleteCustomerEventCommand,
    ListCustomerEventsQuery,
    ListUpcomingEventsQuery,
    RecordEventActionCommand,
    UpdateCustomerEventCommand,
)
from ups_kulka.modules.customer_events.application.ports import (
    CustomerEventsAdminGuard,
    CustomerEventsUnitOfWork,
    CustomerEventsUnitOfWorkFactory,
)
from ups_kulka.modules.customer_events.domain.entities import (
    CustomerEvent,
    EventAction,
    EventType,
    next_occurrence,
)
from ups_kulka.modules.customer_events.domain.errors import (
    CustomerEventNotFound,
    InvalidCustomerEvent,
    InvalidEventAction,
)
from ups_kulka.shared.application.pagination import MAX_LIMIT, Page, PageRequest

KYIV = ZoneInfo("Europe/Kyiv")
MAX_UPCOMING_DAYS = 90
_NON_DIGITS = re.compile(r"\D")

type Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def _event_type(raw: str) -> EventType:
    try:
        return EventType(raw)
    except ValueError as error:
        raise InvalidCustomerEvent("Невідомий тип свята") from error


async def _load(uow: CustomerEventsUnitOfWork, event_id: uuid.UUID) -> CustomerEvent:
    event = await uow.events.get(event_id)
    if event is None:
        raise CustomerEventNotFound
    return event


class _AdminEventsUseCase:
    def __init__(
        self,
        uow_factory: CustomerEventsUnitOfWorkFactory,
        auth: CustomerEventsAdminGuard,
        clock: Clock = utc_now,
    ) -> None:
        self._uow_factory = uow_factory
        self._auth = auth
        self._clock = clock

    def _today(self, now: datetime) -> date:
        return now.astimezone(KYIV).date()

    def _dto(self, event: CustomerEvent, now: datetime) -> CustomerEventDTO:
        return CustomerEventDTO.from_entity(event, today=self._today(now))


class CreateCustomerEvent(_AdminEventsUseCase):
    async def __call__(self, cmd: CreateCustomerEventCommand) -> CustomerEventDTO:
        self._auth.require_admin(cmd.auth_token)
        now = self._clock()
        event = CustomerEvent.create(
            customer_name=cmd.customer_name,
            customer_phone=cmd.customer_phone,
            event_type=_event_type(cmd.event_type),
            title=cmd.title,
            event_date=cmd.event_date,
            now=now,
            repeats_yearly=cmd.repeats_yearly,
            reminder_days=cmd.reminder_days,
            note=cmd.note,
            consent_confirmed=cmd.consent_confirmed,
            source_order_id=cmd.source_order_id,
            source_order_number=cmd.source_order_number,
            source_order_total_kopecks=cmd.source_order_total_kopecks,
            source_items_summary=cmd.source_items_summary,
        )
        async with self._uow_factory() as uow:
            await uow.events.add(event)
            await uow.commit()
        return self._dto(event, now)


class UpdateCustomerEvent(_AdminEventsUseCase):
    async def __call__(self, cmd: UpdateCustomerEventCommand) -> CustomerEventDTO:
        self._auth.require_admin(cmd.auth_token)
        now = self._clock()
        changes = dict(cmd.changes)
        if "event_type" in changes:
            changes["event_type"] = _event_type(str(changes["event_type"]))
        async with self._uow_factory() as uow:
            event = (await _load(uow, cmd.event_id)).update(
                now=now, consent_confirmed=cmd.consent_confirmed, **changes
            )
            await uow.events.update(event)
            await uow.commit()
        return self._dto(event, now)


class DeleteCustomerEvent(_AdminEventsUseCase):
    async def __call__(self, cmd: DeleteCustomerEventCommand) -> None:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            if not await uow.events.delete(cmd.event_id):
                raise CustomerEventNotFound
            await uow.commit()


class RecordCustomerEventAction(_AdminEventsUseCase):
    """The mark belongs to the current occurrence only; next year the event is new again."""

    async def __call__(self, cmd: RecordEventActionCommand) -> CustomerEventDTO:
        self._auth.require_admin(cmd.auth_token)
        try:
            action = EventAction(cmd.action)
        except ValueError as error:
            raise InvalidEventAction from error
        now = self._clock()
        async with self._uow_factory() as uow:
            current = await _load(uow, cmd.event_id)
            occurrence = next_occurrence(
                current.event_date, repeats_yearly=current.repeats_yearly, today=self._today(now)
            )
            event = current.record_action(action, occurrence_date=occurrence, now=now)
            await uow.events.update(event)
            await uow.commit()
        return self._dto(event, now)


def _normalized_filters(filters: CustomerEventFilters) -> CustomerEventFilters:
    if filters.event_type is not None:
        _event_type(filters.event_type)
    if filters.month is not None and not 1 <= filters.month <= 12:
        raise InvalidCustomerEvent("Місяць має бути від 1 до 12")
    q = (filters.q or "").strip() or None
    return CustomerEventFilters(
        q=q,
        event_type=filters.event_type,
        month=filters.month,
        source_order_id=filters.source_order_id,
        q_digits=_phone_digits(q) if q else None,
    )


def _phone_digits(q: str) -> str | None:
    """Digits of a search string when it looks like part of a phone number (3+ digits)."""
    digits = _NON_DIGITS.sub("", q)
    return digits if len(digits) >= 3 else None


class ListCustomerEvents(_AdminEventsUseCase):
    async def __call__(self, query: ListCustomerEventsQuery) -> Page[CustomerEventDTO]:
        self._auth.require_admin(query.auth_token)
        filters = _normalized_filters(query.filters)
        page_request = PageRequest(limit=query.limit, offset=query.offset)
        now = self._clock()
        async with self._uow_factory() as uow:
            page = await uow.events.list_page(filters, page_request)
        return Page(
            items=tuple(self._dto(event, now) for event in page.items),
            total=page.total,
            limit=page.limit,
            offset=page.offset,
        )


class ListUpcomingCustomerEvents(_AdminEventsUseCase):
    """Events whose next occurrence is within ``[today, today + days]``, nearest first."""

    async def __call__(self, query: ListUpcomingEventsQuery) -> list[CustomerEventDTO]:
        self._auth.require_admin(query.auth_token)
        if not 1 <= query.days <= MAX_UPCOMING_DAYS:
            raise InvalidCustomerEvent("Період має бути від 1 до 90 днів")
        if not 1 <= query.limit <= MAX_LIMIT:
            raise InvalidCustomerEvent("Ліміт має бути від 1 до 100")
        now = self._clock()
        today = self._today(now)
        end = today + timedelta(days=query.days)
        months = {(today + timedelta(days=d)).month for d in range(query.days + 1)}
        async with self._uow_factory() as uow:
            one_off = await uow.events.list_one_off_between(today, end)
            recurring = await uow.events.list_recurring_in_months(months)
        dtos = [CustomerEventDTO.from_entity(e, today=today) for e in [*one_off, *recurring]]
        upcoming = [
            dto
            for dto in dtos
            if dto.next_occurrence is not None and today <= dto.next_occurrence <= end
        ]
        upcoming.sort(key=lambda dto: (dto.next_occurrence or end, dto.title, str(dto.id)))
        return upcoming[: query.limit]

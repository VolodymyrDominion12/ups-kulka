"""Customer holiday calendar persistence (specs/019-customer-holidays)."""

import uuid
from collections.abc import Collection
from datetime import date

from sqlalchemy import Select, delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ups_kulka.modules.customer_events.application.dto import CustomerEventFilters
from ups_kulka.modules.customer_events.domain.entities import (
    CustomerEvent,
    EventAction,
    EventType,
)
from ups_kulka.modules.customer_events.domain.errors import CustomerEventNotFound
from ups_kulka.modules.customer_events.infrastructure.tables import CustomerEventRow
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.domain.phone import PhoneNumber


def to_domain(row: CustomerEventRow) -> CustomerEvent:
    return CustomerEvent(
        id=row.id,
        customer_name=row.customer_name,
        customer_phone=PhoneNumber(row.customer_phone),
        event_type=EventType(row.event_type),
        title=row.title,
        event_date=row.event_date,
        repeats_yearly=row.repeats_yearly,
        reminder_days=row.reminder_days,
        note=row.note,
        consent_confirmed_at=row.consent_confirmed_at,
        source_order_id=row.source_order_id,
        source_order_number=row.source_order_number,
        source_order_total_kopecks=row.source_order_total_kopecks,
        source_items_summary=row.source_items_summary,
        last_action=EventAction(row.last_action) if row.last_action else None,
        last_action_for=row.last_action_for,
        last_action_at=row.last_action_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _apply(row: CustomerEventRow, event: CustomerEvent) -> None:
    row.customer_name = event.customer_name
    row.customer_phone = event.customer_phone.value
    row.event_type = event.event_type.value
    row.title = event.title
    row.event_date = event.event_date
    row.event_month = event.event_month
    row.event_day = event.event_day
    row.repeats_yearly = event.repeats_yearly
    row.reminder_days = event.reminder_days
    row.note = event.note
    row.consent_confirmed_at = event.consent_confirmed_at
    row.source_order_id = event.source_order_id
    row.source_order_number = event.source_order_number
    row.source_order_total_kopecks = event.source_order_total_kopecks
    row.source_items_summary = event.source_items_summary
    row.last_action = event.last_action.value if event.last_action else None
    row.last_action_for = event.last_action_for
    row.last_action_at = event.last_action_at
    row.created_at = event.created_at
    row.updated_at = event.updated_at


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _filtered[T](query: Select[T], filters: CustomerEventFilters) -> Select[T]:
    if filters.event_type:
        query = query.where(CustomerEventRow.event_type == filters.event_type)
    if filters.month:
        query = query.where(CustomerEventRow.event_month == filters.month)
    if filters.source_order_id:
        query = query.where(CustomerEventRow.source_order_id == filters.source_order_id)
    if filters.q:
        pattern = f"%{_escape_like(filters.q)}%"
        conditions = [
            CustomerEventRow.customer_name.ilike(pattern, escape="\\"),
            CustomerEventRow.title.ilike(pattern, escape="\\"),
        ]
        if filters.q_digits:
            conditions.append(CustomerEventRow.customer_phone.like(f"%{filters.q_digits}%"))
        query = query.where(or_(*conditions))
    return query


_CALENDAR_ORDER = (
    CustomerEventRow.event_month,
    CustomerEventRow.event_day,
    CustomerEventRow.title,
    CustomerEventRow.id,
)


class SqlAlchemyCustomerEventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, event: CustomerEvent) -> None:
        row = CustomerEventRow(id=event.id)
        _apply(row, event)
        self._session.add(row)
        await self._session.flush()

    async def get(self, event_id: uuid.UUID) -> CustomerEvent | None:
        row = await self._session.get(CustomerEventRow, event_id)
        return to_domain(row) if row else None

    async def update(self, event: CustomerEvent) -> None:
        row = await self._session.get(CustomerEventRow, event.id)
        if row is None:
            raise CustomerEventNotFound
        _apply(row, event)
        await self._session.flush()

    async def delete(self, event_id: uuid.UUID) -> bool:
        result = await self._session.execute(
            delete(CustomerEventRow).where(CustomerEventRow.id == event_id)
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]  # CursorResult has rowcount

    async def delete_by_phone(self, phone: str) -> int:
        result = await self._session.execute(
            delete(CustomerEventRow).where(CustomerEventRow.customer_phone == phone)
        )
        return int(result.rowcount)  # type: ignore[attr-defined]  # CursorResult has rowcount

    async def list_page(
        self, filters: CustomerEventFilters, page: PageRequest
    ) -> Page[CustomerEvent]:
        total = await self._session.scalar(
            _filtered(select(func.count()).select_from(CustomerEventRow), filters)
        )
        rows = await self._session.scalars(
            _filtered(select(CustomerEventRow), filters)
            .order_by(*_CALENDAR_ORDER)
            .limit(page.limit)
            .offset(page.offset)
        )
        return Page(
            items=tuple(to_domain(row) for row in rows),
            total=total or 0,
            limit=page.limit,
            offset=page.offset,
        )

    async def list_one_off_between(self, start: date, end: date) -> list[CustomerEvent]:
        rows = await self._session.scalars(
            select(CustomerEventRow)
            .where(
                CustomerEventRow.repeats_yearly.is_(False),
                CustomerEventRow.event_date.between(start, end),
            )
            .order_by(CustomerEventRow.event_date)
        )
        return [to_domain(row) for row in rows]

    async def list_recurring_in_months(self, months: Collection[int]) -> list[CustomerEvent]:
        if not months:
            return []
        rows = await self._session.scalars(
            select(CustomerEventRow).where(
                CustomerEventRow.repeats_yearly.is_(True),
                CustomerEventRow.event_month.in_(sorted(months)),
            )
        )
        return [to_domain(row) for row in rows]

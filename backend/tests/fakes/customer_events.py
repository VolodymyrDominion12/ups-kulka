"""In-memory fakes of customer_events ports for fast unit tests (no DB)."""

import uuid
from collections.abc import Collection
from datetime import date
from types import TracebackType
from typing import Self

from ups_kulka.modules.customer_events.application.dto import CustomerEventFilters
from ups_kulka.modules.customer_events.domain.entities import CustomerEvent
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.domain.errors import UnauthorizedError


class InMemoryCustomerEventRepository:
    def __init__(self, store: dict[uuid.UUID, CustomerEvent]) -> None:
        self._store = store

    async def add(self, event: CustomerEvent) -> None:
        self._store[event.id] = event

    async def get(self, event_id: uuid.UUID) -> CustomerEvent | None:
        return self._store.get(event_id)

    async def update(self, event: CustomerEvent) -> None:
        self._store[event.id] = event

    async def delete(self, event_id: uuid.UUID) -> bool:
        return self._store.pop(event_id, None) is not None

    async def delete_by_phone(self, phone: str) -> int:
        ids = [i for i, e in self._store.items() if e.customer_phone.value == phone]
        for event_id in ids:
            del self._store[event_id]
        return len(ids)

    async def list_page(
        self, filters: CustomerEventFilters, page: PageRequest
    ) -> Page[CustomerEvent]:
        def matches(e: CustomerEvent) -> bool:
            if filters.event_type and e.event_type.value != filters.event_type:
                return False
            if filters.month and e.event_month != filters.month:
                return False
            if filters.source_order_id and e.source_order_id != filters.source_order_id:
                return False
            if filters.q:
                q = filters.q.lower()
                text_hit = q in e.customer_name.lower() or q in e.title.lower()
                phone_hit = bool(filters.q_digits) and filters.q_digits in e.customer_phone.value
                return text_hit or phone_hit
            return True

        found = sorted(
            filter(matches, self._store.values()),
            key=lambda e: (e.event_month, e.event_day, e.title),
        )
        return Page(
            items=tuple(found[page.offset : page.offset + page.limit]),
            total=len(found),
            limit=page.limit,
            offset=page.offset,
        )

    async def list_one_off_between(self, start: date, end: date) -> list[CustomerEvent]:
        return [
            e for e in self._store.values() if not e.repeats_yearly and start <= e.event_date <= end
        ]

    async def list_recurring_in_months(self, months: Collection[int]) -> list[CustomerEvent]:
        return [e for e in self._store.values() if e.repeats_yearly and e.event_month in months]


class FakeCustomerEventsUow:
    def __init__(self, store: dict[uuid.UUID, CustomerEvent] | None = None) -> None:
        self.store = store if store is not None else {}
        self.events = InMemoryCustomerEventRepository(self.store)
        self.committed = False

    def __call__(self) -> Self:
        return self

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    async def commit(self) -> None:
        self.committed = True

    async def rollback(self) -> None: ...


class FakeEventsAdminGuard:
    def require_admin(self, token: str | None) -> None:
        if token != "good":
            raise UnauthorizedError("no")

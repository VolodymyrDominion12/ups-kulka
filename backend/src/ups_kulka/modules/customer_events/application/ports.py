import uuid
from collections.abc import Callable, Collection
from datetime import date
from typing import Protocol

from ups_kulka.modules.customer_events.application.dto import CustomerEventFilters
from ups_kulka.modules.customer_events.domain.entities import CustomerEvent
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.application.uow import UnitOfWork


class CustomerEventsAdminGuard(Protocol):
    def require_admin(self, token: str | None) -> None: ...


class CustomerEventRepository(Protocol):
    async def add(self, event: CustomerEvent) -> None: ...

    async def get(self, event_id: uuid.UUID) -> CustomerEvent | None: ...

    async def update(self, event: CustomerEvent) -> None: ...

    async def delete(self, event_id: uuid.UUID) -> bool: ...

    async def delete_by_phone(self, phone: str) -> int:
        """Removes every event of the customer in ONE statement; returns how many."""
        ...

    async def list_page(
        self, filters: CustomerEventFilters, page: PageRequest
    ) -> Page[CustomerEvent]:
        """Calendar order (month, day, title); ``total`` plus one page query."""
        ...

    async def list_one_off_between(self, start: date, end: date) -> list[CustomerEvent]:
        """One-off events dated within ``[start, end]`` (one indexed query)."""
        ...

    async def list_recurring_in_months(self, months: Collection[int]) -> list[CustomerEvent]:
        """Yearly events whose month is in ``months`` (one indexed query)."""
        ...


class CustomerEventsUnitOfWork(UnitOfWork, Protocol):
    events: CustomerEventRepository


type CustomerEventsUnitOfWorkFactory = Callable[[], CustomerEventsUnitOfWork]

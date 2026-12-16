"""Public facade of customer_events for other modules (backend/AGENTS.md)."""

from ups_kulka.modules.customer_events.application.ports import CustomerEventsUnitOfWorkFactory
from ups_kulka.shared.domain.phone import PhoneNumber


class CustomerEventsFacade:
    def __init__(self, uow_factory: CustomerEventsUnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def delete_by_phone(self, phone: str) -> int:
        """Erases every holiday of the customer (one statement); returns how many."""
        normalized = PhoneNumber.parse(phone).value
        async with self._uow_factory() as uow:
            deleted = await uow.events.delete_by_phone(normalized)
            await uow.commit()
        return deleted

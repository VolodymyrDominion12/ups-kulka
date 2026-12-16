from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ups_kulka.modules.customer_events.infrastructure.repositories import (
    SqlAlchemyCustomerEventRepository,
)
from ups_kulka.shared.infrastructure.db import SqlAlchemyUnitOfWork


class SqlAlchemyCustomerEventsUnitOfWork(SqlAlchemyUnitOfWork):
    events: SqlAlchemyCustomerEventRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        super().__init__(session_factory)

    async def __aenter__(self) -> "SqlAlchemyCustomerEventsUnitOfWork":
        await super().__aenter__()
        self.events = SqlAlchemyCustomerEventRepository(self.session)
        return self

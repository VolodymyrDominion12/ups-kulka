from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ups_kulka.modules.works.infrastructure.repositories import SqlAlchemyWorkRepository
from ups_kulka.shared.infrastructure.db import SqlAlchemyUnitOfWork


class SqlAlchemyWorksUnitOfWork(SqlAlchemyUnitOfWork):
    works: SqlAlchemyWorkRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        super().__init__(session_factory)

    def _init_repositories(self, session: AsyncSession) -> None:
        self.works = SqlAlchemyWorkRepository(session)

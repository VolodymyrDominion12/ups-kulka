from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from ups_kulka.modules.integrations.infrastructure.repositories import (
    SqlAlchemyIntegrationRepository,
    SqlAlchemySocialPublicationRepository,
)
from ups_kulka.shared.infrastructure.db import SqlAlchemyUnitOfWork


class SqlAlchemyIntegrationsUnitOfWork(SqlAlchemyUnitOfWork):
    integrations: SqlAlchemyIntegrationRepository
    publications: SqlAlchemySocialPublicationRepository

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        super().__init__(session_factory)

    def _init_repositories(self, session: AsyncSession) -> None:
        self.integrations = SqlAlchemyIntegrationRepository(session)
        self.publications = SqlAlchemySocialPublicationRepository(session)

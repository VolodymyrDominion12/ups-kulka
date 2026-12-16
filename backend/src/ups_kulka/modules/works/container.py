from dependency_injector import containers, providers
from sqlalchemy.ext.asyncio import async_sessionmaker

from ups_kulka.modules.works.application.public import WorksFacade
from ups_kulka.modules.works.application.use_cases.list_works import (
    ListAdminWorks,
    ListPublicWorks,
    ListWorksByProduct,
)
from ups_kulka.modules.works.application.use_cases.manage_works import (
    CreateWork,
    DeleteWork,
    GetAdminWork,
    UpdateWork,
)
from ups_kulka.modules.works.infrastructure.adapters import (
    WorkAdminAuthAdapter,
    WorkCatalogAdapter,
    WorkMediaAdapter,
)
from ups_kulka.modules.works.infrastructure.uow import SqlAlchemyWorksUnitOfWork


class WorksContainer(containers.DeclarativeContainer):
    session_factory = providers.Dependency(instance_of=async_sessionmaker)
    media: providers.Dependency[object] = providers.Dependency()
    catalog: providers.Dependency[object] = providers.Dependency()
    admin_auth: providers.Dependency[object] = providers.Dependency()

    uow = providers.Factory(SqlAlchemyWorksUnitOfWork, session_factory=session_factory)
    media_lookup = providers.Factory(WorkMediaAdapter, media=media)
    catalog_lookup = providers.Factory(WorkCatalogAdapter, catalog=catalog)
    auth_adapter = providers.Factory(WorkAdminAuthAdapter, auth=admin_auth)

    facade = providers.Factory(WorksFacade, uow_factory=uow.provider, catalog=catalog_lookup)

    create_work = providers.Factory(
        CreateWork,
        uow_factory=uow.provider,
        media=media_lookup,
        catalog=catalog_lookup,
        auth=auth_adapter,
    )
    update_work = providers.Factory(
        UpdateWork,
        uow_factory=uow.provider,
        media=media_lookup,
        catalog=catalog_lookup,
        auth=auth_adapter,
    )
    get_admin_work = providers.Factory(
        GetAdminWork,
        uow_factory=uow.provider,
        catalog=catalog_lookup,
        auth=auth_adapter,
    )
    delete_work = providers.Factory(DeleteWork, uow_factory=uow.provider, auth=auth_adapter)
    list_admin_works = providers.Factory(
        ListAdminWorks,
        uow_factory=uow.provider,
        catalog=catalog_lookup,
        auth=auth_adapter,
    )
    list_public_works = providers.Factory(
        ListPublicWorks,
        uow_factory=uow.provider,
        catalog=catalog_lookup,
    )
    list_works_by_product = providers.Factory(
        ListWorksByProduct,
        uow_factory=uow.provider,
        catalog=catalog_lookup,
    )

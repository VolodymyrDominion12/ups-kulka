from dependency_injector import containers, providers
from sqlalchemy.ext.asyncio import async_sessionmaker

from ups_kulka.modules.integrations.application.use_cases.manage_integrations import (
    CreateIntegration,
    DeleteIntegration,
    GetIntegration,
    ListIntegrations,
    TestIntegration,
    UpdateIntegration,
)
from ups_kulka.modules.integrations.application.use_cases.publish_social import (
    ListSocialPublications,
    PublishToSocials,
    RetrySocialPublication,
)
from ups_kulka.modules.integrations.infrastructure.adapters import (
    CatalogAndWorksSourceAdapter,
    IntegrationsAdminAuthAdapter,
)
from ups_kulka.modules.integrations.infrastructure.crypto import HmacSecretCipher
from ups_kulka.modules.integrations.infrastructure.publishers import HttpSocialPublisher
from ups_kulka.modules.integrations.infrastructure.uow import SqlAlchemyIntegrationsUnitOfWork


class IntegrationsContainer(containers.DeclarativeContainer):
    session_factory = providers.Dependency(instance_of=async_sessionmaker)
    catalog: providers.Dependency[object] = providers.Dependency()
    works: providers.Dependency[object] = providers.Dependency()
    admin_auth: providers.Dependency[object] = providers.Dependency()
    secret_key: providers.Dependency[str] = providers.Dependency()
    public_base_url: providers.Dependency[str] = providers.Dependency()

    uow = providers.Factory(SqlAlchemyIntegrationsUnitOfWork, session_factory=session_factory)
    cipher = providers.Singleton(HmacSecretCipher, master_key=secret_key)
    publisher = providers.Singleton(HttpSocialPublisher)
    auth_adapter = providers.Factory(IntegrationsAdminAuthAdapter, auth=admin_auth)
    sources = providers.Factory(
        CatalogAndWorksSourceAdapter,
        catalog=catalog,
        works=works,
        public_base_url=public_base_url,
    )

    list_integrations = providers.Factory(
        ListIntegrations, uow_factory=uow.provider, auth=auth_adapter
    )
    get_integration = providers.Factory(GetIntegration, uow_factory=uow.provider, auth=auth_adapter)
    create_integration = providers.Factory(
        CreateIntegration, uow_factory=uow.provider, cipher=cipher, auth=auth_adapter
    )
    update_integration = providers.Factory(
        UpdateIntegration, uow_factory=uow.provider, cipher=cipher, auth=auth_adapter
    )
    delete_integration = providers.Factory(
        DeleteIntegration, uow_factory=uow.provider, auth=auth_adapter
    )
    test_integration = providers.Factory(
        TestIntegration,
        uow_factory=uow.provider,
        cipher=cipher,
        publisher=publisher,
        auth=auth_adapter,
    )
    publish_to_socials = providers.Factory(
        PublishToSocials,
        uow_factory=uow.provider,
        sources=sources,
        cipher=cipher,
        publisher=publisher,
        auth=auth_adapter,
    )
    list_social_publications = providers.Factory(
        ListSocialPublications, uow_factory=uow.provider, auth=auth_adapter
    )
    retry_social_publication = providers.Factory(
        RetrySocialPublication,
        uow_factory=uow.provider,
        sources=sources,
        cipher=cipher,
        publisher=publisher,
        auth=auth_adapter,
    )

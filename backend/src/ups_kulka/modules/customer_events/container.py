from dependency_injector import containers, providers
from sqlalchemy.ext.asyncio import async_sessionmaker

from ups_kulka.modules.customer_events.application.public import CustomerEventsFacade
from ups_kulka.modules.customer_events.application.use_cases.manage_events import (
    CreateCustomerEvent,
    DeleteCustomerEvent,
    ListCustomerEvents,
    ListUpcomingCustomerEvents,
    RecordCustomerEventAction,
    UpdateCustomerEvent,
)
from ups_kulka.modules.customer_events.infrastructure.adapters import (
    CustomerEventsAdminAuthAdapter,
)
from ups_kulka.modules.customer_events.infrastructure.uow import (
    SqlAlchemyCustomerEventsUnitOfWork,
)


class CustomerEventsContainer(containers.DeclarativeContainer):
    session_factory = providers.Dependency(instance_of=async_sessionmaker)
    admin_auth: providers.Dependency[object] = providers.Dependency()

    uow = providers.Factory(SqlAlchemyCustomerEventsUnitOfWork, session_factory=session_factory)
    auth_adapter = providers.Factory(CustomerEventsAdminAuthAdapter, auth=admin_auth)

    list_events = providers.Factory(ListCustomerEvents, uow_factory=uow.provider, auth=auth_adapter)
    list_upcoming = providers.Factory(
        ListUpcomingCustomerEvents, uow_factory=uow.provider, auth=auth_adapter
    )
    create_event = providers.Factory(
        CreateCustomerEvent, uow_factory=uow.provider, auth=auth_adapter
    )
    update_event = providers.Factory(
        UpdateCustomerEvent, uow_factory=uow.provider, auth=auth_adapter
    )
    delete_event = providers.Factory(
        DeleteCustomerEvent, uow_factory=uow.provider, auth=auth_adapter
    )
    record_action = providers.Factory(
        RecordCustomerEventAction, uow_factory=uow.provider, auth=auth_adapter
    )

    # Public facade for other modules (specs/020-customers: erase personal data).
    facade = providers.Singleton(CustomerEventsFacade, uow_factory=uow.provider)

"""Composition root: the ONLY place that knows every layer and connects them."""

from dependency_injector import containers, providers

from ups_kulka.modules.admin_auth.container import AdminAuthContainer
from ups_kulka.modules.banners.container import BannersContainer
from ups_kulka.modules.catalog.container import CatalogContainer
from ups_kulka.modules.customer_events.container import CustomerEventsContainer
from ups_kulka.modules.integrations.container import IntegrationsContainer
from ups_kulka.modules.media.container import MediaContainer
from ups_kulka.modules.notifications.container import NotificationsContainer
from ups_kulka.modules.orders.container import OrdersContainer
from ups_kulka.modules.payments.container import PaymentsContainer
from ups_kulka.modules.works.container import WorksContainer
from ups_kulka.settings import Settings
from ups_kulka.shared.infrastructure.db import create_engine, create_session_factory


class Container(containers.DeclarativeContainer):
    settings = providers.Singleton(Settings)

    engine = providers.Singleton(
        create_engine,
        database_url=settings.provided.database_url,
        echo=settings.provided.sql_echo,
    )
    session_factory = providers.Singleton(create_session_factory, engine=engine)

    # One sub-container per module; add new modules here.
    admin_auth = providers.Container(
        AdminAuthContainer,
        admin_password=settings.provided.admin_password,
        admin_secret_key=settings.provided.admin_secret_key,
    )
    media = providers.Container(
        MediaContainer,
        session_factory=session_factory,
        media_root=settings.provided.media_root,
        admin_auth=admin_auth.facade,
    )
    catalog = providers.Container(
        CatalogContainer,
        session_factory=session_factory,
        media=media.facade,
        admin_auth=admin_auth.facade,
    )
    banners = providers.Container(
        BannersContainer,
        session_factory=session_factory,
        media=media.facade,
        catalog=catalog.facade,
        admin_auth=admin_auth.facade,
    )
    works = providers.Container(
        WorksContainer,
        session_factory=session_factory,
        media=media.facade,
        catalog=catalog.facade,
        admin_auth=admin_auth.facade,
    )
    integrations = providers.Container(
        IntegrationsContainer,
        session_factory=session_factory,
        catalog=catalog.facade,
        works=works.facade,
        admin_auth=admin_auth.facade,
        secret_key=settings.provided.effective_integrations_secret_key,
        public_base_url=settings.provided.public_base_url,
    )
    customer_events = providers.Container(
        CustomerEventsContainer,
        session_factory=session_factory,
        admin_auth=admin_auth.facade,
    )
    notifications = providers.Container(
        NotificationsContainer,
        telegram_bot_token=settings.provided.telegram_bot_token,
        telegram_chat_id=settings.provided.telegram_chat_id,
    )
    payments = providers.Container(
        PaymentsContainer,
        session_factory=session_factory,
        monobank_token=settings.provided.monobank_token,
        public_base_url=settings.provided.public_base_url,
        notifications=notifications.facade,
    )
    # Modules talk to each other only through public facades, connected here.
    orders = providers.Container(
        OrdersContainer,
        session_factory=session_factory,
        catalog=catalog.facade,
        payments=payments.facade,
        notifications=notifications.facade,
        admin_auth=admin_auth.facade,
    )

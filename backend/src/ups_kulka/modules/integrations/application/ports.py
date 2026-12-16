"""Ports for the integrations module."""

import uuid
from collections.abc import Callable, Sequence
from typing import Protocol

from ups_kulka.modules.integrations.application.dto import (
    PublishRequest,
    PublishResult,
    SocialContentSnapshot,
    TestConnectionResult,
)
from ups_kulka.modules.integrations.domain.entities import (
    Integration,
    ProviderType,
    PublicationSourceType,
    SocialPublication,
)
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.application.uow import UnitOfWork


class IntegrationsAdminGuard(Protocol):
    def require_admin(self, token: str | None) -> None: ...


class SecretCipher(Protocol):
    def encrypt(self, plaintext: str) -> str: ...

    def decrypt(self, ciphertext: str) -> str: ...

    def mask(self, plaintext: str) -> str: ...


class SocialSourceLookup(Protocol):
    async def get_content(
        self, source_type: PublicationSourceType, source_id: uuid.UUID
    ) -> SocialContentSnapshot | None: ...


class SocialPublisherPort(Protocol):
    async def test_connection(
        self,
        *,
        provider: ProviderType,
        dry_run: bool,
        config: dict[str, str],
        secret: str | None,
    ) -> TestConnectionResult: ...

    async def publish(self, request: PublishRequest) -> PublishResult: ...


class IntegrationRepository(Protocol):
    async def add(self, integration: Integration, encrypted_secret: str | None) -> None: ...

    async def save(
        self,
        integration: Integration,
        *,
        encrypted_secret: str | None,
        update_secret: bool,
    ) -> None: ...

    async def delete(self, integration_id: uuid.UUID) -> bool: ...

    async def get_by_id(
        self, integration_id: uuid.UUID
    ) -> tuple[Integration, str | None] | None: ...

    async def get_many_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> list[tuple[Integration, str | None]]: ...

    async def list_all(
        self,
        *,
        is_enabled: bool | None = None,
        provider: str | None = None,
    ) -> list[Integration]: ...


class SocialPublicationRepository(Protocol):
    async def add_many(self, publications: Sequence[SocialPublication]) -> None: ...

    async def save(self, publication: SocialPublication) -> None: ...

    async def get_by_id(self, publication_id: uuid.UUID) -> SocialPublication | None: ...

    async def list_page(
        self,
        *,
        source_type: str | None,
        source_id: uuid.UUID | None,
        integration_id: uuid.UUID | None,
        status: str | None,
        page: PageRequest,
    ) -> Page[SocialPublication]: ...


class IntegrationsUnitOfWork(UnitOfWork, Protocol):
    integrations: IntegrationRepository
    publications: SocialPublicationRepository


type IntegrationsUnitOfWorkFactory = Callable[[], IntegrationsUnitOfWork]

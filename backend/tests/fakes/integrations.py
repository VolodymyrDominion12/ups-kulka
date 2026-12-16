"""In-memory fakes of integrations ports for fast unit tests (no DB / no network)."""

import uuid
from collections.abc import Sequence
from types import TracebackType
from typing import Self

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
    PublicationStatus,
    SocialPublication,
)
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.domain.errors import UnauthorizedError


class FakeIntegrationsAdminGuard:
    def __init__(self, expected_header: str = "Bearer valid") -> None:
        self._expected_header = expected_header

    def require_admin(self, token: str | None) -> None:
        if token != self._expected_header:
            raise UnauthorizedError("Потрібна авторизація адміністратора")


class FakeSocialSourceLookup:
    def __init__(self, items: Sequence[SocialContentSnapshot] = ()) -> None:
        self.store: dict[tuple[PublicationSourceType, uuid.UUID], SocialContentSnapshot] = {
            (item.source_type, item.source_id): item for item in items
        }

    async def get_content(
        self, source_type: PublicationSourceType, source_id: uuid.UUID
    ) -> SocialContentSnapshot | None:
        return self.store.get((source_type, source_id))


class FakeSocialPublisher:
    def __init__(self) -> None:
        self.publish_calls: list[PublishRequest] = []
        self.fail_providers: set[ProviderType] = set()
        self.test_ok: bool = True

    async def test_connection(
        self,
        *,
        provider: ProviderType,
        dry_run: bool,
        config: dict[str, str],
        secret: str | None,
    ) -> TestConnectionResult:
        if dry_run:
            return TestConnectionResult(ok=True, message="dry-run ok")
        if self.test_ok:
            return TestConnectionResult(ok=True, message=f"connected:{provider.value}")
        return TestConnectionResult(ok=False, message="connection refused")

    async def publish(self, request: PublishRequest) -> PublishResult:
        self.publish_calls.append(request)
        if request.dry_run:
            return PublishResult(status=PublicationStatus.DRY_RUN, external_id="dry-1")
        if request.provider in self.fail_providers:
            return PublishResult(status=PublicationStatus.FAILED, error_message="provider error")
        return PublishResult(
            status=PublicationStatus.PUBLISHED,
            external_id=f"{request.provider.value}-123",
            external_url=f"https://example.com/{request.provider.value}/123",
        )


class InMemoryIntegrationRepository:
    def __init__(self, store: dict[uuid.UUID, tuple[Integration, str | None]]) -> None:
        self._store = store

    async def add(self, integration: Integration, encrypted_secret: str | None) -> None:
        self._store[integration.id] = (integration, encrypted_secret)

    async def save(
        self,
        integration: Integration,
        *,
        encrypted_secret: str | None,
        update_secret: bool,
    ) -> None:
        existing_secret = self._store[integration.id][1] if integration.id in self._store else None
        secret_to_store = encrypted_secret if update_secret else existing_secret
        self._store[integration.id] = (integration, secret_to_store)

    async def delete(self, integration_id: uuid.UUID) -> bool:
        return self._store.pop(integration_id, None) is not None

    async def get_by_id(self, integration_id: uuid.UUID) -> tuple[Integration, str | None] | None:
        return self._store.get(integration_id)

    async def get_many_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> list[tuple[Integration, str | None]]:
        return [self._store[iid] for iid in ids if iid in self._store]

    async def list_all(
        self,
        *,
        is_enabled: bool | None = None,
        provider: str | None = None,
    ) -> list[Integration]:
        items = [pair[0] for pair in self._store.values()]
        if is_enabled is not None:
            items = [i for i in items if i.is_enabled == is_enabled]
        if provider is not None:
            items = [i for i in items if i.provider.value == provider]
        items.sort(key=lambda i: (i.created_at, i.id), reverse=True)
        return items


class InMemorySocialPublicationRepository:
    def __init__(self, store: dict[uuid.UUID, SocialPublication]) -> None:
        self._store = store

    async def add_many(self, publications: Sequence[SocialPublication]) -> None:
        for pub in publications:
            self._store[pub.id] = pub

    async def save(self, publication: SocialPublication) -> None:
        self._store[publication.id] = publication

    async def get_by_id(self, publication_id: uuid.UUID) -> SocialPublication | None:
        return self._store.get(publication_id)

    async def list_page(
        self,
        *,
        source_type: str | None,
        source_id: uuid.UUID | None,
        integration_id: uuid.UUID | None,
        status: str | None,
        page: PageRequest,
    ) -> Page[SocialPublication]:
        items = list(self._store.values())
        if source_type is not None:
            items = [p for p in items if p.source_type.value == source_type]
        if source_id is not None:
            items = [p for p in items if p.source_id == source_id]
        if integration_id is not None:
            items = [p for p in items if p.integration_id == integration_id]
        if status is not None:
            items = [p for p in items if p.status.value == status]
        items.sort(key=lambda p: (p.created_at, p.id), reverse=True)
        return Page(
            items=tuple(items[page.offset : page.offset + page.limit]),
            total=len(items),
            limit=page.limit,
            offset=page.offset,
        )


class FakeIntegrationsUnitOfWork:
    def __init__(self) -> None:
        self.committed_integrations: dict[uuid.UUID, tuple[Integration, str | None]] = {}
        self.committed_publications: dict[uuid.UUID, SocialPublication] = {}
        self.commits = 0

    def __call__(self) -> Self:
        return self

    async def __aenter__(self) -> Self:
        self._integrations = dict(self.committed_integrations)
        self._publications = dict(self.committed_publications)
        self.integrations = InMemoryIntegrationRepository(self._integrations)
        self.publications = InMemorySocialPublicationRepository(self._publications)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    async def commit(self) -> None:
        self.committed_integrations = dict(self._integrations)
        self.committed_publications = dict(self._publications)
        self.commits += 1

    async def rollback(self) -> None:
        return None

"""Ports for the works module."""

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from ups_kulka.modules.works.application.dto import WorkProductRefDTO
from ups_kulka.modules.works.domain.entities import Work
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.application.uow import UnitOfWork


@dataclass(frozen=True, slots=True)
class WorkMediaSnapshot:
    media_id: uuid.UUID
    url_prefix: str
    blur_data_url: str
    width: int
    height: int


class WorkAdminGuard(Protocol):
    def require_admin(self, token: str | None) -> None: ...


class WorkMediaLookup(Protocol):
    async def get_media_snapshots(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, WorkMediaSnapshot]: ...


class WorkCatalogLookup(Protocol):
    async def get_products_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, WorkProductRefDTO]: ...

    async def get_product_id_by_slug(self, slug: str) -> uuid.UUID | None: ...


class WorkRepository(Protocol):
    async def add(self, work: Work) -> None: ...

    async def save(self, work: Work) -> None: ...

    async def delete(self, work_id: uuid.UUID) -> bool: ...

    async def slug_exists(self, slug: str) -> bool: ...

    async def get_by_id(self, work_id: uuid.UUID) -> Work | None: ...

    async def list_public(
        self,
        *,
        product_id: uuid.UUID | None,
        page: PageRequest,
    ) -> Page[Work]:
        """Must run a constant number of SQL queries regardless of page size (no N+1)."""
        ...

    async def list_by_product(self, product_id: uuid.UUID, *, limit: int) -> list[Work]:
        """Active works linked to `product_id`, newest first, constant query count."""
        ...

    async def list_for_admin(
        self,
        *,
        q: str | None,
        is_active: bool | None,
        product_id: uuid.UUID | None,
        page: PageRequest,
    ) -> Page[Work]:
        """Must run a constant number of SQL queries regardless of page size (no N+1)."""
        ...


class WorksUnitOfWork(UnitOfWork, Protocol):
    works: WorkRepository


type WorksUnitOfWorkFactory = Callable[[], WorksUnitOfWork]

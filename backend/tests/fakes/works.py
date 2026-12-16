"""In-memory fakes of works ports for fast unit tests (no DB)."""

import uuid
from collections.abc import Sequence
from types import TracebackType
from typing import Self

from ups_kulka.modules.works.application.dto import WorkProductRefDTO
from ups_kulka.modules.works.application.ports import WorkMediaSnapshot
from ups_kulka.modules.works.domain.entities import Work
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.domain.errors import UnauthorizedError


class FakeWorkAdminGuard:
    def __init__(self, expected_header: str = "Bearer valid") -> None:
        self._expected_header = expected_header

    def require_admin(self, token: str | None) -> None:
        if token != self._expected_header:
            raise UnauthorizedError("Потрібна авторизація адміністратора")


class FakeWorkMediaLookup:
    def __init__(self, *media_ids: uuid.UUID) -> None:
        self.snapshots: dict[uuid.UUID, WorkMediaSnapshot] = {
            mid: WorkMediaSnapshot(
                media_id=mid,
                url_prefix=f"/media/{mid}",
                blur_data_url="data:image/webp;base64,AAA",
                width=800,
                height=1000,
            )
            for mid in media_ids
        }

    async def get_media_snapshots(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, WorkMediaSnapshot]:
        return {mid: self.snapshots[mid] for mid in ids if mid in self.snapshots}


class FakeWorkCatalogLookup:
    def __init__(self, products: Sequence[WorkProductRefDTO] = ()) -> None:
        self.by_id: dict[uuid.UUID, WorkProductRefDTO] = {p.id: p for p in products}

    async def get_products_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, WorkProductRefDTO]:
        return {pid: self.by_id[pid] for pid in ids if pid in self.by_id}

    async def get_product_id_by_slug(self, slug: str) -> uuid.UUID | None:
        for p in self.by_id.values():
            if p.slug == slug and p.is_active:
                return p.id
        return None


class InMemoryWorkRepository:
    def __init__(self, store: dict[uuid.UUID, Work]) -> None:
        self._store = store

    async def add(self, work: Work) -> None:
        self._store[work.id] = work

    async def save(self, work: Work) -> None:
        self._store[work.id] = work

    async def delete(self, work_id: uuid.UUID) -> bool:
        return self._store.pop(work_id, None) is not None

    async def slug_exists(self, slug: str) -> bool:
        return any(w.slug == slug for w in self._store.values())

    async def get_by_id(self, work_id: uuid.UUID) -> Work | None:
        return self._store.get(work_id)

    async def list_public(
        self,
        *,
        product_id: uuid.UUID | None,
        page: PageRequest,
    ) -> Page[Work]:
        items = [w for w in self._store.values() if w.is_active]
        if product_id is not None:
            items = [w for w in items if product_id in w.product_ids]
        items.sort(key=lambda w: (w.created_at, w.id), reverse=True)
        return Page(
            items=tuple(items[page.offset : page.offset + page.limit]),
            total=len(items),
            limit=page.limit,
            offset=page.offset,
        )

    async def list_by_product(self, product_id: uuid.UUID, *, limit: int) -> list[Work]:
        items = [w for w in self._store.values() if w.is_active and product_id in w.product_ids]
        items.sort(key=lambda w: (w.created_at, w.id), reverse=True)
        return items[:limit]

    async def list_for_admin(
        self,
        *,
        q: str | None,
        is_active: bool | None,
        product_id: uuid.UUID | None,
        page: PageRequest,
    ) -> Page[Work]:
        items = list(self._store.values())
        if is_active is not None:
            items = [w for w in items if w.is_active == is_active]
        if product_id is not None:
            items = [w for w in items if product_id in w.product_ids]
        if q and q.strip():
            needle = q.strip().lower()
            items = [
                w for w in items if needle in w.title.lower() or needle in w.description.lower()
            ]
        items.sort(key=lambda w: (w.created_at, w.id), reverse=True)
        return Page(
            items=tuple(items[page.offset : page.offset + page.limit]),
            total=len(items),
            limit=page.limit,
            offset=page.offset,
        )


class FakeWorksUnitOfWork:
    def __init__(self) -> None:
        self.committed: dict[uuid.UUID, Work] = {}
        self.commits = 0

    def __call__(self) -> Self:
        return self

    async def __aenter__(self) -> Self:
        self._works = dict(self.committed)
        self.works = InMemoryWorkRepository(self._works)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        return None

    async def commit(self) -> None:
        self.committed = dict(self._works)
        self.commits += 1

    async def rollback(self) -> None:
        return None

"""Query use cases for 'Наші роботи' (admin + storefront)."""

import uuid

from ups_kulka.modules.works.application.dto import (
    ListAdminWorksQuery,
    ListPublicWorksQuery,
    ListWorksByProductQuery,
    WorkDTO,
)
from ups_kulka.modules.works.application.ports import (
    WorkAdminGuard,
    WorkCatalogLookup,
    WorksUnitOfWorkFactory,
)
from ups_kulka.modules.works.domain.entities import DEFAULT_PRODUCT_WORKS_LIMIT, Work
from ups_kulka.shared.application.pagination import Page, PageRequest


async def _hydrate_works(
    works: tuple[Work, ...] | list[Work],
    catalog: WorkCatalogLookup,
    *,
    only_active_products: bool,
) -> tuple[WorkDTO, ...]:
    all_product_ids: list[uuid.UUID] = []
    for work in works:
        all_product_ids.extend(work.product_ids)
    product_map = await catalog.get_products_by_ids(all_product_ids) if all_product_ids else {}
    return tuple(
        WorkDTO.from_entity(work, product_map, only_active_products=only_active_products)
        for work in works
    )


class ListAdminWorks:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        catalog: WorkCatalogLookup,
        auth: WorkAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._catalog = catalog
        self._auth = auth

    async def __call__(self, query: ListAdminWorksQuery) -> Page[WorkDTO]:
        self._auth.require_admin(query.auth_token)
        page_req = PageRequest(limit=query.limit, offset=query.offset)
        async with self._uow_factory() as uow:
            page = await uow.works.list_for_admin(
                q=query.q,
                is_active=query.is_active,
                product_id=query.product_id,
                page=page_req,
            )
        items = await _hydrate_works(page.items, self._catalog, only_active_products=False)
        return Page(items=items, total=page.total, limit=page.limit, offset=page.offset)


class ListPublicWorks:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        catalog: WorkCatalogLookup,
    ) -> None:
        self._uow_factory = uow_factory
        self._catalog = catalog

    async def __call__(self, query: ListPublicWorksQuery) -> Page[WorkDTO]:
        page_req = PageRequest(limit=query.limit, offset=query.offset)
        product_id: uuid.UUID | None = None
        if query.product_slug:
            product_id = await self._catalog.get_product_id_by_slug(query.product_slug)
            if product_id is None:
                return Page(items=(), total=0, limit=page_req.limit, offset=page_req.offset)
        async with self._uow_factory() as uow:
            page = await uow.works.list_public(product_id=product_id, page=page_req)
        items = await _hydrate_works(page.items, self._catalog, only_active_products=True)
        return Page(items=items, total=page.total, limit=page.limit, offset=page.offset)


class ListWorksByProduct:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        catalog: WorkCatalogLookup,
    ) -> None:
        self._uow_factory = uow_factory
        self._catalog = catalog

    async def __call__(self, query: ListWorksByProductQuery) -> list[WorkDTO]:
        limit = max(1, min(query.limit, DEFAULT_PRODUCT_WORKS_LIMIT))
        product_id = await self._catalog.get_product_id_by_slug(query.product_slug)
        if product_id is None:
            return []
        async with self._uow_factory() as uow:
            works = await uow.works.list_by_product(product_id, limit=limit)
        hydrated = await _hydrate_works(works, self._catalog, only_active_products=True)
        return list(hydrated)

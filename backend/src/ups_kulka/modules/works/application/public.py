"""Public facade of the works module: the ONLY entry point for other modules."""

import uuid

from ups_kulka.modules.works.application.dto import WorkForSocial
from ups_kulka.modules.works.application.ports import WorkCatalogLookup, WorksUnitOfWorkFactory

__all__ = ["WorkForSocial", "WorksFacade"]


class WorksFacade:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        catalog: WorkCatalogLookup,
    ) -> None:
        self._uow_factory = uow_factory
        self._catalog = catalog

    async def work_for_social(self, work_id: uuid.UUID) -> WorkForSocial | None:
        """Read-only snapshot of a portfolio work for cross-posting."""
        async with self._uow_factory() as uow:
            work = await uow.works.get_by_id(work_id)
        if work is None:
            return None
        products = await self._catalog.get_products_by_ids(work.product_ids)
        names = tuple(products[pid].name for pid in work.product_ids if pid in products)
        return WorkForSocial(
            id=work.id,
            slug=work.slug,
            title=work.title,
            description=work.description,
            is_active=work.is_active,
            image_prefixes=tuple(img.url_prefix for img in work.images),
            product_names=names,
        )

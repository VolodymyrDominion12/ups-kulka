"""Public facade of the catalog module: the ONLY entry point for other modules."""

import uuid
from collections.abc import Sequence

from ups_kulka.modules.catalog.application.dto import (
    ProductAnalyticsInfo,
    ProductForOrder,
    ProductForSocial,
    ProductImageDTO,
    ProductSummaryInfo,
    TagDTO,
)
from ups_kulka.modules.catalog.application.ports import CatalogUnitOfWorkFactory

__all__ = [
    "CatalogFacade",
    "ProductAnalyticsInfo",
    "ProductForOrder",
    "ProductForSocial",
    "ProductImageDTO",
    "ProductSummaryInfo",
]


class CatalogFacade:
    def __init__(self, uow_factory: CatalogUnitOfWorkFactory) -> None:
        self._uow_factory = uow_factory

    async def products_for_order(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, ProductForOrder]:
        """Current name and price of each product, active or not; unknown ids are absent."""
        unique_ids = list(dict.fromkeys(ids))
        async with self._uow_factory() as uow:
            products = await uow.products.get_for_order(unique_ids)
        return {product.id: product for product in products}

    async def existing_tag_slugs(self, slugs: Sequence[str]) -> set[str]:
        """Which of ``slugs`` are real tags (one query)."""
        unique = list(dict.fromkeys(slugs))
        if not unique:
            return set()
        async with self._uow_factory() as uow:
            tags = await uow.tags.get_by_slugs(unique)
        return {tag.slug.value for tag in tags}

    async def products_for_analytics(self) -> list[ProductAnalyticsInfo]:
        """All products with their tags for marketing analytics."""
        async with self._uow_factory() as uow:
            products = await uow.products.list_all_for_analytics()
        return [
            ProductAnalyticsInfo(
                id=p.id,
                slug=p.slug.value,
                name=p.name,
                price_kopecks=p.price.kopecks,
                is_active=p.is_active,
                created_at=p.created_at,
                tags=tuple(TagDTO.from_entity(t) for t in p.tags),
            )
            for p in products
        ]

    async def products_summary_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, ProductSummaryInfo]:
        """Batch lookup of product summaries with cover image; unknown ids are absent."""
        unique_ids = list(dict.fromkeys(ids))
        if not unique_ids:
            return {}
        async with self._uow_factory() as uow:
            products = await uow.products.get_many_by_ids(unique_ids)
        return {
            p.id: ProductSummaryInfo(
                id=p.id,
                slug=p.slug.value,
                name=p.name,
                price_kopecks=p.price.kopecks,
                is_active=p.is_active,
                cover_image=ProductImageDTO.from_entity(p.images[0]) if p.images else None,
            )
            for p in products
        }

    async def product_id_by_slug(self, slug: str, *, active_only: bool = True) -> uuid.UUID | None:
        """Resolve a product slug to its UUID in a single SQL query (or None)."""
        async with self._uow_factory() as uow:
            return await uow.products.get_id_by_slug(slug, active_only=active_only)

    async def product_for_social(self, product_id: uuid.UUID) -> ProductForSocial | None:
        """Read-only product snapshot for cross-posting to social networks."""
        async with self._uow_factory() as uow:
            product = await uow.products.get_by_id(product_id)
        if product is None:
            return None
        return ProductForSocial(
            id=product.id,
            slug=product.slug.value,
            name=product.name,
            description=product.description,
            price_kopecks=product.price.kopecks,
            is_active=product.is_active,
            image_prefixes=tuple(img.url_prefix for img in product.images),
        )

import uuid
from collections.abc import Sequence

from ups_kulka.modules.admin_auth.application.public import AdminAuthFacade
from ups_kulka.modules.catalog.application.public import CatalogFacade
from ups_kulka.modules.media.application.public import MediaFacade
from ups_kulka.modules.works.application.dto import WorkImageDTO, WorkProductRefDTO
from ups_kulka.modules.works.application.ports import WorkMediaSnapshot


class WorkAdminAuthAdapter:
    def __init__(self, auth: AdminAuthFacade) -> None:
        self._auth = auth

    def require_admin(self, token: str | None) -> None:
        self._auth.verify_token(token)


class WorkMediaAdapter:
    def __init__(self, media: MediaFacade) -> None:
        self._media = media

    async def get_media_snapshots(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, WorkMediaSnapshot]:
        assets = await self._media.get_assets(ids)
        return {
            mid: WorkMediaSnapshot(
                media_id=asset.id,
                url_prefix=asset.url_prefix,
                blur_data_url=asset.blur_data_url,
                width=asset.width,
                height=asset.height,
            )
            for mid, asset in assets.items()
        }


class WorkCatalogAdapter:
    def __init__(self, catalog: CatalogFacade) -> None:
        self._catalog = catalog

    async def get_products_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> dict[uuid.UUID, WorkProductRefDTO]:
        summaries = await self._catalog.products_summary_by_ids(ids)
        result: dict[uuid.UUID, WorkProductRefDTO] = {}
        for pid, info in summaries.items():
            cover = (
                WorkImageDTO(
                    media_id=info.cover_image.media_id,
                    position=info.cover_image.position,
                    url_prefix=info.cover_image.url_prefix,
                    blur_data_url=info.cover_image.blur_data_url,
                    width=info.cover_image.width,
                    height=info.cover_image.height,
                    variants=info.cover_image.variants,
                )
                if info.cover_image is not None
                else None
            )
            result[pid] = WorkProductRefDTO(
                id=info.id,
                slug=info.slug,
                name=info.name,
                price_kopecks=info.price_kopecks,
                is_active=info.is_active,
                cover_image=cover,
            )
        return result

    async def get_product_id_by_slug(self, slug: str) -> uuid.UUID | None:
        return await self._catalog.product_id_by_slug(slug, active_only=True)

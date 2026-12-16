import uuid

from ups_kulka.modules.admin_auth.application.public import AdminAuthFacade
from ups_kulka.modules.catalog.application.public import CatalogFacade
from ups_kulka.modules.integrations.application.dto import SocialContentSnapshot
from ups_kulka.modules.integrations.domain.entities import PublicationSourceType
from ups_kulka.modules.works.application.public import WorksFacade


class IntegrationsAdminAuthAdapter:
    def __init__(self, auth: AdminAuthFacade) -> None:
        self._auth = auth

    def require_admin(self, token: str | None) -> None:
        self._auth.verify_token(token)


class CatalogAndWorksSourceAdapter:
    def __init__(
        self,
        *,
        catalog: CatalogFacade,
        works: WorksFacade,
        public_base_url: str,
    ) -> None:
        self._catalog = catalog
        self._works = works
        self._base_url = public_base_url.rstrip("/")

    async def get_content(
        self, source_type: PublicationSourceType, source_id: uuid.UUID
    ) -> SocialContentSnapshot | None:
        if source_type == PublicationSourceType.PRODUCT:
            product = await self._catalog.product_for_social(source_id)
            if product is None:
                return None
            return SocialContentSnapshot(
                source_type=source_type,
                source_id=product.id,
                title=product.name,
                description=product.description,
                public_url=f"{self._base_url}/tovar/{product.slug}",
                image_urls=tuple(self._to_public_image(p) for p in product.image_prefixes),
                price_kopecks=product.price_kopecks,
            )

        work = await self._works.work_for_social(source_id)
        if work is None:
            return None
        return SocialContentSnapshot(
            source_type=source_type,
            source_id=work.id,
            title=work.title,
            description=work.description,
            public_url=f"{self._base_url}/nashi-roboty#{work.slug}",
            image_urls=tuple(self._to_public_image(p) for p in work.image_prefixes),
            price_kopecks=None,
        )

    def _to_public_image(self, url_prefix: str) -> str:
        clean = url_prefix.rstrip("/")
        if clean.startswith(("http://", "https://")):
            return f"{clean}/1280w.webp"
        return f"{self._base_url}{clean}/1280w.webp"

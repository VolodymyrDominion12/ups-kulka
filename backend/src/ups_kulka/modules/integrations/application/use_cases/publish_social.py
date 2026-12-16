"""Cross-posting and publication history use cases (specs/022-social-integrations)."""

from ups_kulka.modules.integrations.application.dto import (
    ListSocialPublicationsQuery,
    PublishRequest,
    PublishToSocialsCommand,
    RetrySocialPublicationCommand,
    SocialPublicationDTO,
    SocialPublishBatchDTO,
)
from ups_kulka.modules.integrations.application.ports import (
    IntegrationsAdminGuard,
    IntegrationsUnitOfWorkFactory,
    SecretCipher,
    SocialPublisherPort,
    SocialSourceLookup,
)
from ups_kulka.modules.integrations.domain.caption import render_caption
from ups_kulka.modules.integrations.domain.entities import (
    PublicationSourceType,
    PublicationStatus,
    SocialPublication,
)
from ups_kulka.modules.integrations.domain.errors import (
    IntegrationNotFound,
    InvalidPublicationRequest,
    PublicationNotFound,
    PublicationSourceNotFound,
)
from ups_kulka.shared.application.pagination import Page, PageRequest


def _parse_source_type(raw: str) -> PublicationSourceType:
    try:
        return PublicationSourceType(raw.strip().lower())
    except ValueError as exc:
        raise InvalidPublicationRequest(
            f"Невідомий тип джерела '{raw}': очікується 'product' або 'work'"
        ) from exc


class PublishToSocials:
    """Publish a product or portfolio work to one or more configured integrations."""

    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        sources: SocialSourceLookup,
        cipher: SecretCipher,
        publisher: SocialPublisherPort,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._sources = sources
        self._cipher = cipher
        self._publisher = publisher
        self._auth = auth

    async def __call__(self, cmd: PublishToSocialsCommand) -> SocialPublishBatchDTO:
        self._auth.require_admin(cmd.auth_token)
        source_type = _parse_source_type(cmd.source_type)
        unique_ids = list(dict.fromkeys(cmd.integration_ids))
        if not unique_ids:
            raise InvalidPublicationRequest("Оберіть хоча б одну інтеграцію для публікації")

        content = await self._sources.get_content(source_type, cmd.source_id)
        if content is None:
            raise PublicationSourceNotFound(source_type.value, str(cmd.source_id))

        async with self._uow_factory() as uow:
            found_pairs = await uow.integrations.get_many_by_ids(unique_ids)

        by_id = {entity.id: (entity, enc) for entity, enc in found_pairs}
        missing = [str(iid) for iid in unique_ids if iid not in by_id]
        if missing:
            raise IntegrationNotFound(missing[0])

        publications: list[SocialPublication] = []
        caption_override = cmd.caption_override.strip() if cmd.caption_override else ""

        # Perform network calls outside DB transaction so one channel never blocks another or DB.
        for iid in unique_ids:
            integration, encrypted = by_id[iid]
            caption = caption_override or render_caption(
                integration.caption_template,
                is_product=(source_type == PublicationSourceType.PRODUCT),
                name=content.title,
                description=content.description,
                url=content.public_url,
                price_kopecks=content.price_kopecks,
            )
            if not integration.is_enabled:
                publications.append(
                    SocialPublication.create(
                        integration=integration,
                        source_type=source_type,
                        source_id=content.source_id,
                        source_title=content.title,
                        status=PublicationStatus.FAILED,
                        caption=caption,
                        image_urls=content.image_urls,
                        error_message="Інтеграція вимкнена в налаштуваннях",
                    )
                )
                continue

            plaintext_secret = self._cipher.decrypt(encrypted) if encrypted else None
            result = await self._publisher.publish(
                PublishRequest(
                    integration_name=integration.name,
                    provider=integration.provider,
                    dry_run=integration.dry_run,
                    config=integration.config,
                    secret=plaintext_secret,
                    source_type=source_type,
                    source_id=content.source_id,
                    title=content.title,
                    caption=caption,
                    public_url=content.public_url,
                    image_urls=content.image_urls,
                    price_kopecks=content.price_kopecks,
                )
            )
            publications.append(
                SocialPublication.create(
                    integration=integration,
                    source_type=source_type,
                    source_id=content.source_id,
                    source_title=content.title,
                    status=result.status,
                    caption=caption,
                    image_urls=content.image_urls,
                    external_id=result.external_id,
                    external_url=result.external_url,
                    error_message=result.error_message,
                )
            )

        async with self._uow_factory() as uow:
            await uow.publications.add_many(publications)
            await uow.commit()

        return SocialPublishBatchDTO(
            results=tuple(SocialPublicationDTO.from_entity(p) for p in publications)
        )


class ListSocialPublications:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._auth = auth

    async def __call__(self, query: ListSocialPublicationsQuery) -> Page[SocialPublicationDTO]:
        self._auth.require_admin(query.auth_token)
        source_type = _parse_source_type(query.source_type).value if query.source_type else None
        status_filter: str | None = None
        if query.status:
            try:
                status_filter = PublicationStatus(query.status.strip().lower()).value
            except ValueError as exc:
                raise InvalidPublicationRequest(f"Невідомий статус '{query.status}'") from exc

        page_req = PageRequest(limit=query.limit, offset=query.offset)
        async with self._uow_factory() as uow:
            page = await uow.publications.list_page(
                source_type=source_type,
                source_id=query.source_id,
                integration_id=query.integration_id,
                status=status_filter,
                page=page_req,
            )
        return Page(
            items=tuple(SocialPublicationDTO.from_entity(item) for item in page.items),
            total=page.total,
            limit=page.limit,
            offset=page.offset,
        )


class RetrySocialPublication:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        sources: SocialSourceLookup,
        cipher: SecretCipher,
        publisher: SocialPublisherPort,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._sources = sources
        self._cipher = cipher
        self._publisher = publisher
        self._auth = auth

    async def __call__(self, cmd: RetrySocialPublicationCommand) -> SocialPublicationDTO:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            pub = await uow.publications.get_by_id(cmd.publication_id)
            if pub is None:
                raise PublicationNotFound(str(cmd.publication_id))
            if pub.integration_id is None:
                raise InvalidPublicationRequest("Інтеграцію для цієї публікації вже видалено")
            found = await uow.integrations.get_by_id(pub.integration_id)
            if found is None:
                raise IntegrationNotFound(str(pub.integration_id))
            integration, encrypted = found

        if not integration.is_enabled:
            raise InvalidPublicationRequest("Інтеграція вимкнена — увімкніть її перед повтором")

        content = await self._sources.get_content(pub.source_type, pub.source_id)
        public_url = content.public_url if content is not None else ""
        image_urls = content.image_urls if content is not None else pub.image_urls
        price_kopecks = content.price_kopecks if content is not None else None
        plaintext_secret = self._cipher.decrypt(encrypted) if encrypted else None

        result = await self._publisher.publish(
            PublishRequest(
                integration_name=integration.name,
                provider=integration.provider,
                dry_run=integration.dry_run,
                config=integration.config,
                secret=plaintext_secret,
                source_type=pub.source_type,
                source_id=pub.source_id,
                title=pub.source_title,
                caption=pub.caption,
                public_url=public_url,
                image_urls=image_urls,
                price_kopecks=price_kopecks,
            )
        )
        pub.apply_result(
            status=result.status,
            external_id=result.external_id,
            external_url=result.external_url,
            error_message=result.error_message,
        )

        async with self._uow_factory() as uow:
            await uow.publications.save(pub)
            await uow.commit()

        return SocialPublicationDTO.from_entity(pub)

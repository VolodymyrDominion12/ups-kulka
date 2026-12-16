"""Admin CRUD use cases for 'Наші роботи' (specs/021-our-works)."""

import uuid
from collections.abc import Sequence

from ups_kulka.modules.works.application.dto import (
    CreateWorkCommand,
    UpdateWorkCommand,
    WorkDTO,
    WorkIdCommand,
    WorkProductRefDTO,
)
from ups_kulka.modules.works.application.ports import (
    WorkAdminGuard,
    WorkCatalogLookup,
    WorkMediaLookup,
    WorksUnitOfWork,
    WorksUnitOfWorkFactory,
)
from ups_kulka.modules.works.domain.entities import (
    Work,
    WorkImage,
    validate_work_slug,
    work_slug_base,
)
from ups_kulka.modules.works.domain.errors import (
    UnknownWorkMedia,
    UnknownWorkProducts,
    WorkNotFound,
)


async def _resolve_images(
    media_ids: Sequence[uuid.UUID],
    media_lookup: WorkMediaLookup,
) -> tuple[WorkImage, ...]:
    unique_ids = list(dict.fromkeys(media_ids))
    if not unique_ids:
        return ()
    snapshots = await media_lookup.get_media_snapshots(unique_ids)
    missing = [str(mid) for mid in unique_ids if mid not in snapshots]
    if missing:
        raise UnknownWorkMedia(missing)
    return tuple(
        WorkImage(
            media_id=mid,
            position=idx,
            url_prefix=snapshots[mid].url_prefix,
            blur_data_url=snapshots[mid].blur_data_url,
            width=snapshots[mid].width,
            height=snapshots[mid].height,
        )
        for idx, mid in enumerate(unique_ids)
    )


async def _resolve_products(
    product_ids: Sequence[uuid.UUID],
    catalog: WorkCatalogLookup,
) -> dict[uuid.UUID, WorkProductRefDTO]:
    unique_ids = list(dict.fromkeys(product_ids))
    if not unique_ids:
        return {}
    found = await catalog.get_products_by_ids(unique_ids)
    missing = [str(pid) for pid in unique_ids if pid not in found]
    if missing:
        raise UnknownWorkProducts(missing)
    return found


async def _pick_unique_slug(uow: WorksUnitOfWork, base: str) -> str:
    if not await uow.works.slug_exists(base):
        return base
    suffix = 2
    while True:
        candidate = f"{base[:132]}-{suffix}"
        if not await uow.works.slug_exists(candidate):
            return candidate
        suffix += 1


class CreateWork:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        media: WorkMediaLookup,
        catalog: WorkCatalogLookup,
        auth: WorkAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._media = media
        self._catalog = catalog
        self._auth = auth

    async def __call__(self, cmd: CreateWorkCommand) -> WorkDTO:
        self._auth.require_admin(cmd.auth_token)
        images = await _resolve_images(cmd.media_ids, self._media)
        product_map = await _resolve_products(cmd.product_ids, self._catalog)
        base_slug = (
            validate_work_slug(cmd.slug)
            if cmd.slug and cmd.slug.strip()
            else work_slug_base(cmd.title)
        )

        async with self._uow_factory() as uow:
            slug = await _pick_unique_slug(uow, base_slug)
            work = Work.create(
                slug=slug,
                title=cmd.title,
                description=cmd.description,
                is_active=cmd.is_active,
                images=images,
                product_ids=tuple(dict.fromkeys(cmd.product_ids)),
            )
            await uow.works.add(work)
            await uow.commit()

        return WorkDTO.from_entity(work, product_map)


class UpdateWork:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        media: WorkMediaLookup,
        catalog: WorkCatalogLookup,
        auth: WorkAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._media = media
        self._catalog = catalog
        self._auth = auth

    async def __call__(self, cmd: UpdateWorkCommand) -> WorkDTO:
        self._auth.require_admin(cmd.auth_token)
        new_images = (
            await _resolve_images(cmd.media_ids, self._media) if cmd.media_ids is not None else None
        )
        new_product_ids = (
            tuple(dict.fromkeys(cmd.product_ids)) if cmd.product_ids is not None else None
        )
        if new_product_ids is not None:
            await _resolve_products(new_product_ids, self._catalog)

        async with self._uow_factory() as uow:
            work = await uow.works.get_by_id(cmd.work_id)
            if work is None:
                raise WorkNotFound(str(cmd.work_id))
            work.update(
                title=cmd.title,
                description=cmd.description,
                is_active=cmd.is_active,
                images=new_images,
                product_ids=new_product_ids,
            )
            await uow.works.save(work)
            await uow.commit()

        product_map = await self._catalog.get_products_by_ids(work.product_ids)
        return WorkDTO.from_entity(work, product_map)


class GetAdminWork:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        catalog: WorkCatalogLookup,
        auth: WorkAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._catalog = catalog
        self._auth = auth

    async def __call__(self, cmd: WorkIdCommand) -> WorkDTO:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            work = await uow.works.get_by_id(cmd.work_id)
        if work is None:
            raise WorkNotFound(str(cmd.work_id))
        product_map = await self._catalog.get_products_by_ids(work.product_ids)
        return WorkDTO.from_entity(work, product_map)


class DeleteWork:
    def __init__(
        self,
        uow_factory: WorksUnitOfWorkFactory,
        auth: WorkAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._auth = auth

    async def __call__(self, cmd: WorkIdCommand) -> None:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            deleted = await uow.works.delete(cmd.work_id)
            if not deleted:
                raise WorkNotFound(str(cmd.work_id))
            await uow.commit()

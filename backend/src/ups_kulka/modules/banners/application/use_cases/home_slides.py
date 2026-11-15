"""Home slider: storefront read and admin management (specs/018-home-slider)."""

import uuid
from collections.abc import Sequence

from ups_kulka.modules.banners.application.dto import (
    AdminSlideDTO,
    CreateSlideCommand,
    HomeSlideDTO,
    ListSlidesQuery,
    ReorderSlidesCommand,
    SlideIdCommand,
    UpdateSlideCommand,
)
from ups_kulka.modules.banners.application.ports import (
    AdminGuard,
    BannerUnitOfWork,
    BannerUnitOfWorkFactory,
    MediaLookup,
)
from ups_kulka.modules.banners.domain.errors import (
    BannerImageNotFound,
    InvalidSlideOrder,
    SlideNotFound,
)
from ups_kulka.modules.banners.domain.slides import MAX_ACTIVE_SLIDES, HomeSlide, SlideTone
from ups_kulka.shared.application.pagination import MAX_LIMIT, Page, PageRequest


def _media_ids(slides: Sequence[HomeSlide]) -> list[uuid.UUID]:
    ids = (mid for s in slides for mid in (s.media_id, s.media_mobile_id) if mid)
    return list(dict.fromkeys(ids))


class GetHomeSlides:
    """Switched-on slides for the storefront; a slide whose photo vanished is skipped."""

    def __init__(self, uow_factory: BannerUnitOfWorkFactory, media: MediaLookup) -> None:
        self._uow_factory = uow_factory
        self._media = media

    async def __call__(self) -> list[HomeSlideDTO]:
        async with self._uow_factory() as uow:
            slides = await uow.slides.list_active(MAX_ACTIVE_SLIDES)
        ids = _media_ids(slides)
        images = await self._media.get_images(ids) if ids else {}
        result: list[HomeSlideDTO] = []
        for slide in slides:
            image = images.get(slide.media_id)
            if image is None:
                continue
            mobile = images.get(slide.media_mobile_id) if slide.media_mobile_id else None
            result.append(HomeSlideDTO.from_slide(slide, image, mobile))
        return result


async def _load(uow: BannerUnitOfWork, slide_id: uuid.UUID) -> HomeSlide:
    slide = await uow.slides.get(slide_id)
    if slide is None:
        raise SlideNotFound
    return slide


class _AdminSlideUseCase:
    def __init__(
        self,
        uow_factory: BannerUnitOfWorkFactory,
        media: MediaLookup,
        auth: AdminGuard | None = None,
    ) -> None:
        self._uow_factory = uow_factory
        self._media = media
        self._auth = auth

    def _require_admin(self, token: str | None) -> None:
        if self._auth is not None:
            self._auth.require_admin(token)

    async def _to_dtos(self, slides: Sequence[HomeSlide]) -> list[AdminSlideDTO]:
        """One batch media lookup for the whole list (no N+1)."""
        ids = _media_ids(slides)
        images = await self._media.get_images(ids) if ids else {}
        return [AdminSlideDTO.from_slide(slide, images) for slide in slides]

    async def _check_photos(self, slide: HomeSlide) -> None:
        ids = _media_ids([slide])
        if len(await self._media.get_images(ids)) != len(ids):
            raise BannerImageNotFound


class ListSlides(_AdminSlideUseCase):
    async def __call__(self, query: ListSlidesQuery) -> Page[AdminSlideDTO]:
        self._require_admin(query.auth_token)
        async with self._uow_factory() as uow:
            page = await uow.slides.list_page(PageRequest(limit=query.limit, offset=query.offset))
        items = await self._to_dtos(page.items)
        return Page(items=tuple(items), total=page.total, limit=page.limit, offset=page.offset)


class CreateSlide(_AdminSlideUseCase):
    """A new slide goes to the end of the slider."""

    async def __call__(self, cmd: CreateSlideCommand) -> AdminSlideDTO:
        self._require_admin(cmd.auth_token)
        draft = HomeSlide.create(
            headline=cmd.headline,
            media_id=cmd.media_id,
            eyebrow=cmd.eyebrow,
            subtitle=cmd.subtitle,
            cta_label=cmd.cta_label,
            cta_url=cmd.cta_url,
            media_mobile_id=cmd.media_mobile_id,
            image_alt=cmd.image_alt,
            tone=SlideTone(cmd.tone),
            is_active=cmd.is_active,
        )
        await self._check_photos(draft)
        async with self._uow_factory() as uow:
            slide = draft.revise(position=await uow.slides.next_position())
            await uow.slides.add(slide)
            await uow.commit()
        return (await self._to_dtos([slide]))[0]


class UpdateSlide(_AdminSlideUseCase):
    async def __call__(self, cmd: UpdateSlideCommand) -> AdminSlideDTO:
        self._require_admin(cmd.auth_token)
        changes = dict(cmd.changes)
        if "tone" in changes:
            changes["tone"] = SlideTone(changes["tone"])
        async with self._uow_factory() as uow:
            current = await _load(uow, cmd.slide_id)
            slide = current.revise(**changes)
            if (
                slide.media_id != current.media_id
                or slide.media_mobile_id != current.media_mobile_id
            ):
                await self._check_photos(slide)
            await uow.slides.update(slide)
            await uow.commit()
        return (await self._to_dtos([slide]))[0]


class ReorderSlides(_AdminSlideUseCase):
    """The admin sends every slide id in the new order."""

    async def __call__(self, cmd: ReorderSlidesCommand) -> list[AdminSlideDTO]:
        self._require_admin(cmd.auth_token)
        if len(set(cmd.ids)) != len(cmd.ids):
            raise InvalidSlideOrder
        async with self._uow_factory() as uow:
            if await uow.slides.all_ids() != set(cmd.ids):
                raise InvalidSlideOrder
            await uow.slides.reorder(cmd.ids)
            limit = min(max(len(cmd.ids), 1), MAX_LIMIT)
            page = await uow.slides.list_page(PageRequest(limit=limit, offset=0))
            await uow.commit()
        return await self._to_dtos(page.items)


class DeleteSlide(_AdminSlideUseCase):
    async def __call__(self, cmd: SlideIdCommand) -> None:
        self._require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            if not await uow.slides.delete(cmd.slide_id):
                raise SlideNotFound
            await uow.commit()

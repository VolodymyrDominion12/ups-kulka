import uuid
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Protocol

from ups_kulka.modules.banners.application.dto import BannerImageDTO
from ups_kulka.modules.banners.domain.entities import BannerCampaign
from ups_kulka.modules.banners.domain.slides import HomeSlide
from ups_kulka.shared.application.pagination import Page, PageRequest
from ups_kulka.shared.application.uow import UnitOfWork


class AdminGuard(Protocol):
    def require_admin(self, token: str | None) -> None: ...


class TagLookup(Protocol):
    async def existing_slugs(self, slugs: Sequence[str]) -> set[str]:
        """Which tag slugs exist, via the catalog module's public facade."""
        ...


class BannerRepository(Protocol):
    async def add(self, campaign: BannerCampaign) -> None: ...

    async def get_active(self, now: datetime) -> BannerCampaign | None:
        """Published and pinned first, then the campaign covering ``now``, in ONE query."""
        ...

    async def get(self, campaign_id: uuid.UUID) -> BannerCampaign | None: ...

    async def clear_pinned(self, keep_id: uuid.UUID) -> None:
        """Drop the manual override from every campaign except ``keep_id`` (one UPDATE)."""
        ...

    async def list_page(self, page: PageRequest) -> Page[BannerCampaign]:
        """Newest period first; ``total`` plus one page query."""
        ...

    async def update(self, campaign: BannerCampaign) -> None: ...

    async def delete(self, campaign_id: uuid.UUID) -> bool: ...


class SlideRepository(Protocol):
    """Home slider slides (specs/018-home-slider)."""

    async def add(self, slide: HomeSlide) -> None: ...

    async def get(self, slide_id: uuid.UUID) -> HomeSlide | None: ...

    async def list_active(self, limit: int) -> list[HomeSlide]:
        """Switched-on slides in display order (one indexed query)."""
        ...

    async def list_page(self, page: PageRequest) -> Page[HomeSlide]:
        """Display order; ``total`` plus one page query."""
        ...

    async def next_position(self) -> int:
        """Position after the last slide (0 for an empty slider)."""
        ...

    async def all_ids(self) -> set[uuid.UUID]: ...

    async def reorder(self, ids: Sequence[uuid.UUID]) -> None:
        """``ids[i]`` gets position ``i``, in ONE UPDATE."""
        ...

    async def update(self, slide: HomeSlide) -> None: ...

    async def delete(self, slide_id: uuid.UUID) -> bool: ...


class BannerUnitOfWork(UnitOfWork, Protocol):
    banners: BannerRepository
    slides: SlideRepository


type BannerUnitOfWorkFactory = Callable[[], BannerUnitOfWork]


class MediaLookup(Protocol):
    async def get_images(self, ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, BannerImageDTO]:
        """Batch lookup via the media module's public facade."""
        ...

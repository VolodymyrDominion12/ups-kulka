"""Home slider persistence (specs/018-home-slider)."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import case, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ups_kulka.modules.banners.domain.errors import SlideNotFound
from ups_kulka.modules.banners.domain.slides import HomeSlide, SlideTone
from ups_kulka.modules.banners.infrastructure.tables import HomeSlideRow
from ups_kulka.shared.application.pagination import Page, PageRequest


def slide_to_domain(row: HomeSlideRow) -> HomeSlide:
    return HomeSlide(
        id=row.id,
        eyebrow=row.eyebrow,
        headline=row.headline,
        subtitle=row.subtitle,
        cta_label=row.cta_label,
        cta_url=row.cta_url,
        media_id=row.media_id,
        media_mobile_id=row.media_mobile_id,
        image_alt=row.image_alt,
        tone=SlideTone(row.tone),
        position=row.position,
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _apply(row: HomeSlideRow, slide: HomeSlide) -> None:
    row.eyebrow = slide.eyebrow
    row.headline = slide.headline
    row.subtitle = slide.subtitle
    row.cta_label = slide.cta_label
    row.cta_url = slide.cta_url
    row.media_id = slide.media_id
    row.media_mobile_id = slide.media_mobile_id
    row.image_alt = slide.image_alt
    row.tone = slide.tone.value
    row.position = slide.position
    row.is_active = slide.is_active
    row.created_at = slide.created_at
    row.updated_at = slide.updated_at


_ORDER = (HomeSlideRow.position, HomeSlideRow.id)


class SqlAlchemySlideRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, slide: HomeSlide) -> None:
        row = HomeSlideRow(id=slide.id)
        _apply(row, slide)
        self._session.add(row)
        await self._session.flush()

    async def get(self, slide_id: uuid.UUID) -> HomeSlide | None:
        row = await self._session.get(HomeSlideRow, slide_id)
        return slide_to_domain(row) if row else None

    async def list_active(self, limit: int) -> list[HomeSlide]:
        rows = await self._session.scalars(
            select(HomeSlideRow)
            .where(HomeSlideRow.is_active.is_(True))
            .order_by(*_ORDER)
            .limit(limit)
        )
        return [slide_to_domain(row) for row in rows]

    async def list_page(self, page: PageRequest) -> Page[HomeSlide]:
        total = await self._session.scalar(select(func.count()).select_from(HomeSlideRow))
        rows = await self._session.scalars(
            select(HomeSlideRow).order_by(*_ORDER).limit(page.limit).offset(page.offset)
        )
        return Page(
            items=tuple(slide_to_domain(row) for row in rows),
            total=total or 0,
            limit=page.limit,
            offset=page.offset,
        )

    async def next_position(self) -> int:
        last = await self._session.scalar(select(func.max(HomeSlideRow.position)))
        return 0 if last is None else last + 1

    async def all_ids(self) -> set[uuid.UUID]:
        return set(await self._session.scalars(select(HomeSlideRow.id)))

    async def reorder(self, ids: Sequence[uuid.UUID]) -> None:
        if not ids:
            return
        positions = {slide_id: index for index, slide_id in enumerate(ids)}
        await self._session.execute(
            update(HomeSlideRow)
            .where(HomeSlideRow.id.in_(list(positions)))
            .values(
                position=case(positions, value=HomeSlideRow.id),
                updated_at=datetime.now(UTC),
            )
            .execution_options(synchronize_session=False)
        )
        self._session.expire_all()

    async def update(self, slide: HomeSlide) -> None:
        row = await self._session.get(HomeSlideRow, slide.id)
        if row is None:
            raise SlideNotFound
        _apply(row, slide)
        await self._session.flush()

    async def delete(self, slide_id: uuid.UUID) -> bool:
        result = await self._session.execute(
            delete(HomeSlideRow).where(HomeSlideRow.id == slide_id)
        )
        return bool(result.rowcount)  # type: ignore[attr-defined]  # CursorResult has rowcount

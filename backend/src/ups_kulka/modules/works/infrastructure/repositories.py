import uuid

from sqlalchemy import ColumnElement, delete, exists, func, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ups_kulka.modules.works.domain.entities import Work
from ups_kulka.modules.works.infrastructure.mappers import work_to_domain
from ups_kulka.modules.works.infrastructure.tables import WorkMediaRow, WorkProductRow, WorkRow
from ups_kulka.shared.application.pagination import Page, PageRequest


class SqlAlchemyWorkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, work: Work) -> None:
        self._session.add(
            WorkRow(
                id=work.id,
                slug=work.slug,
                title=work.title,
                description=work.description,
                is_active=work.is_active,
                created_at=work.created_at,
                updated_at=work.updated_at,
            )
        )
        await self._session.flush()
        await self._insert_children(work)

    async def save(self, work: Work) -> None:
        await self._session.execute(
            update(WorkRow)
            .where(WorkRow.id == work.id)
            .values(
                title=work.title,
                description=work.description,
                is_active=work.is_active,
                updated_at=work.updated_at,
            )
        )
        await self._session.execute(delete(WorkMediaRow).where(WorkMediaRow.work_id == work.id))
        await self._session.execute(delete(WorkProductRow).where(WorkProductRow.work_id == work.id))
        await self._insert_children(work)

    async def _insert_children(self, work: Work) -> None:
        if work.images:
            await self._session.execute(
                insert(WorkMediaRow),
                [
                    {
                        "work_id": work.id,
                        "position": img.position,
                        "media_id": img.media_id,
                        "url_prefix": img.url_prefix,
                        "blur_data_url": img.blur_data_url,
                        "width": img.width,
                        "height": img.height,
                    }
                    for img in work.images
                ],
            )
        if work.product_ids:
            await self._session.execute(
                insert(WorkProductRow),
                [
                    {"work_id": work.id, "product_id": pid, "position": idx}
                    for idx, pid in enumerate(work.product_ids)
                ],
            )

    async def delete(self, work_id: uuid.UUID) -> bool:
        result = await self._session.execute(
            delete(WorkRow).where(WorkRow.id == work_id).returning(WorkRow.id)
        )
        return result.scalar_one_or_none() is not None

    async def slug_exists(self, slug: str) -> bool:
        stmt = select(exists().where(WorkRow.slug == slug))
        return bool(await self._session.scalar(stmt))

    async def get_by_id(self, work_id: uuid.UUID) -> Work | None:
        stmt = (
            select(WorkRow)
            .options(selectinload(WorkRow.media), selectinload(WorkRow.product_links))
            .where(WorkRow.id == work_id)
        )
        row = await self._session.scalar(stmt)
        return work_to_domain(row) if row is not None else None

    async def list_public(
        self,
        *,
        product_id: uuid.UUID | None,
        page: PageRequest,
    ) -> Page[Work]:
        conditions: list[ColumnElement[bool]] = [WorkRow.is_active.is_(True)]
        if product_id is not None:
            conditions.append(
                exists()
                .where(WorkProductRow.work_id == WorkRow.id)
                .where(WorkProductRow.product_id == product_id)
            )
        return await self._paginate(conditions, page)

    async def list_by_product(self, product_id: uuid.UUID, *, limit: int) -> list[Work]:
        stmt = (
            select(WorkRow)
            .join(WorkProductRow, WorkProductRow.work_id == WorkRow.id)
            .options(selectinload(WorkRow.media), selectinload(WorkRow.product_links))
            .where(WorkRow.is_active.is_(True), WorkProductRow.product_id == product_id)
            .order_by(WorkRow.created_at.desc(), WorkRow.id.desc())
            .limit(limit)
        )
        rows = await self._session.scalars(stmt)
        return [work_to_domain(row) for row in rows]

    async def list_for_admin(
        self,
        *,
        q: str | None,
        is_active: bool | None,
        product_id: uuid.UUID | None,
        page: PageRequest,
    ) -> Page[Work]:
        conditions: list[ColumnElement[bool]] = []
        if is_active is not None:
            conditions.append(WorkRow.is_active.is_(is_active))
        if product_id is not None:
            conditions.append(
                exists()
                .where(WorkProductRow.work_id == WorkRow.id)
                .where(WorkProductRow.product_id == product_id)
            )
        if q and q.strip():
            pattern = f"%{q.strip()}%"
            conditions.append(or_(WorkRow.title.ilike(pattern), WorkRow.description.ilike(pattern)))
        return await self._paginate(conditions, page)

    async def _paginate(
        self,
        conditions: list[ColumnElement[bool]],
        page: PageRequest,
    ) -> Page[Work]:
        total = await self._session.scalar(
            select(func.count()).select_from(WorkRow).where(*conditions)
        )
        rows = await self._session.scalars(
            select(WorkRow)
            .options(selectinload(WorkRow.media), selectinload(WorkRow.product_links))
            .where(*conditions)
            .order_by(WorkRow.created_at.desc(), WorkRow.id.desc())
            .limit(page.limit)
            .offset(page.offset)
        )
        return Page(
            items=tuple(work_to_domain(row) for row in rows),
            total=total or 0,
            limit=page.limit,
            offset=page.offset,
        )

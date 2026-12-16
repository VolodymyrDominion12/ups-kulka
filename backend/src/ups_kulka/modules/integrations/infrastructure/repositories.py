import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import ColumnElement, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ups_kulka.modules.integrations.domain.entities import Integration, SocialPublication
from ups_kulka.modules.integrations.infrastructure.mappers import (
    integration_to_domain,
    publication_to_domain,
)
from ups_kulka.modules.integrations.infrastructure.tables import (
    IntegrationRow,
    SocialPublicationRow,
)
from ups_kulka.shared.application.pagination import Page, PageRequest


class SqlAlchemyIntegrationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, integration: Integration, encrypted_secret: str | None) -> None:
        self._session.add(
            IntegrationRow(
                id=integration.id,
                name=integration.name,
                provider=integration.provider.value,
                is_enabled=integration.is_enabled,
                auto_select=integration.auto_select,
                dry_run=integration.dry_run,
                caption_template=integration.caption_template,
                config=dict(integration.config),
                encrypted_secret=encrypted_secret,
                secret_hint=integration.secret_hint,
                last_tested_at=integration.last_tested_at,
                last_test_ok=integration.last_test_ok,
                last_test_message=integration.last_test_message,
                created_at=integration.created_at,
                updated_at=integration.updated_at,
            )
        )
        await self._session.flush()

    async def save(
        self,
        integration: Integration,
        *,
        encrypted_secret: str | None,
        update_secret: bool,
    ) -> None:
        values: dict[str, Any] = {
            "name": integration.name,
            "is_enabled": integration.is_enabled,
            "auto_select": integration.auto_select,
            "dry_run": integration.dry_run,
            "caption_template": integration.caption_template,
            "config": dict(integration.config),
            "last_tested_at": integration.last_tested_at,
            "last_test_ok": integration.last_test_ok,
            "last_test_message": integration.last_test_message,
            "updated_at": integration.updated_at,
        }
        if update_secret:
            values["encrypted_secret"] = encrypted_secret
            values["secret_hint"] = integration.secret_hint
        await self._session.execute(
            update(IntegrationRow).where(IntegrationRow.id == integration.id).values(**values)
        )

    async def delete(self, integration_id: uuid.UUID) -> bool:
        result = await self._session.execute(
            delete(IntegrationRow)
            .where(IntegrationRow.id == integration_id)
            .returning(IntegrationRow.id)
        )
        return result.scalar_one_or_none() is not None

    async def get_by_id(self, integration_id: uuid.UUID) -> tuple[Integration, str | None] | None:
        row = await self._session.scalar(
            select(IntegrationRow).where(IntegrationRow.id == integration_id)
        )
        if row is None:
            return None
        return integration_to_domain(row), row.encrypted_secret

    async def get_many_by_ids(
        self, ids: Sequence[uuid.UUID]
    ) -> list[tuple[Integration, str | None]]:
        if not ids:
            return []
        rows = await self._session.scalars(select(IntegrationRow).where(IntegrationRow.id.in_(ids)))
        return [(integration_to_domain(row), row.encrypted_secret) for row in rows]

    async def list_all(
        self,
        *,
        is_enabled: bool | None = None,
        provider: str | None = None,
    ) -> list[Integration]:
        conditions: list[ColumnElement[bool]] = []
        if is_enabled is not None:
            conditions.append(IntegrationRow.is_enabled.is_(is_enabled))
        if provider is not None:
            conditions.append(IntegrationRow.provider == provider)
        stmt = (
            select(IntegrationRow)
            .where(*conditions)
            .order_by(IntegrationRow.created_at.desc(), IntegrationRow.id.desc())
        )
        rows = await self._session.scalars(stmt)
        return [integration_to_domain(row) for row in rows]


class SqlAlchemySocialPublicationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add_many(self, publications: Sequence[SocialPublication]) -> None:
        for pub in publications:
            self._session.add(
                SocialPublicationRow(
                    id=pub.id,
                    integration_id=pub.integration_id,
                    integration_name=pub.integration_name,
                    provider=pub.provider.value,
                    source_type=pub.source_type.value,
                    source_id=pub.source_id,
                    source_title=pub.source_title,
                    status=pub.status.value,
                    caption=pub.caption,
                    image_urls=list(pub.image_urls),
                    external_id=pub.external_id,
                    external_url=pub.external_url,
                    error_message=pub.error_message,
                    created_at=pub.created_at,
                    updated_at=pub.updated_at,
                )
            )
        await self._session.flush()

    async def save(self, publication: SocialPublication) -> None:
        await self._session.execute(
            update(SocialPublicationRow)
            .where(SocialPublicationRow.id == publication.id)
            .values(
                status=publication.status.value,
                external_id=publication.external_id,
                external_url=publication.external_url,
                error_message=publication.error_message,
                updated_at=publication.updated_at,
            )
        )

    async def get_by_id(self, publication_id: uuid.UUID) -> SocialPublication | None:
        row = await self._session.scalar(
            select(SocialPublicationRow).where(SocialPublicationRow.id == publication_id)
        )
        return publication_to_domain(row) if row is not None else None

    async def list_page(
        self,
        *,
        source_type: str | None,
        source_id: uuid.UUID | None,
        integration_id: uuid.UUID | None,
        status: str | None,
        page: PageRequest,
    ) -> Page[SocialPublication]:
        conditions: list[ColumnElement[bool]] = []
        if source_type is not None:
            conditions.append(SocialPublicationRow.source_type == source_type)
        if source_id is not None:
            conditions.append(SocialPublicationRow.source_id == source_id)
        if integration_id is not None:
            conditions.append(SocialPublicationRow.integration_id == integration_id)
        if status is not None:
            conditions.append(SocialPublicationRow.status == status)

        total = await self._session.scalar(
            select(func.count()).select_from(SocialPublicationRow).where(*conditions)
        )
        rows = await self._session.scalars(
            select(SocialPublicationRow)
            .where(*conditions)
            .order_by(SocialPublicationRow.created_at.desc(), SocialPublicationRow.id.desc())
            .limit(page.limit)
            .offset(page.offset)
        )
        return Page(
            items=tuple(publication_to_domain(row) for row in rows),
            total=total or 0,
            limit=page.limit,
            offset=page.offset,
        )

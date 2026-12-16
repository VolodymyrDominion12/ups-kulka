"""Admin CRUD and connection test use cases for integrations (specs/022)."""

from datetime import UTC, datetime

from ups_kulka.modules.integrations.application.dto import (
    CreateIntegrationCommand,
    IntegrationDTO,
    IntegrationIdCommand,
    IntegrationTestDTO,
    ListIntegrationsQuery,
    UpdateIntegrationCommand,
)
from ups_kulka.modules.integrations.application.ports import (
    IntegrationsAdminGuard,
    IntegrationsUnitOfWorkFactory,
    SecretCipher,
    SocialPublisherPort,
)
from ups_kulka.modules.integrations.domain.entities import Integration, parse_provider
from ups_kulka.modules.integrations.domain.errors import IntegrationNotFound


class ListIntegrations:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._auth = auth

    async def __call__(self, query: ListIntegrationsQuery) -> list[IntegrationDTO]:
        self._auth.require_admin(query.auth_token)
        provider_filter = parse_provider(query.provider).value if query.provider else None
        async with self._uow_factory() as uow:
            items = await uow.integrations.list_all(
                is_enabled=query.is_enabled,
                provider=provider_filter,
            )
        return [IntegrationDTO.from_entity(item) for item in items]


class GetIntegration:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._auth = auth

    async def __call__(self, cmd: IntegrationIdCommand) -> IntegrationDTO:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            found = await uow.integrations.get_by_id(cmd.integration_id)
        if found is None:
            raise IntegrationNotFound(str(cmd.integration_id))
        integration, _ = found
        return IntegrationDTO.from_entity(integration)


class CreateIntegration:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        cipher: SecretCipher,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._cipher = cipher
        self._auth = auth

    async def __call__(self, cmd: CreateIntegrationCommand) -> IntegrationDTO:
        self._auth.require_admin(cmd.auth_token)
        raw_secret = cmd.secret.strip() if cmd.secret else ""
        encrypted_secret = self._cipher.encrypt(raw_secret) if raw_secret else None
        hint = self._cipher.mask(raw_secret) if raw_secret else ""

        integration = Integration.create(
            name=cmd.name,
            provider=cmd.provider,
            is_enabled=cmd.is_enabled,
            auto_select=cmd.auto_select,
            dry_run=cmd.dry_run,
            caption_template=cmd.caption_template,
            config=dict(cmd.config),
            has_secret=bool(raw_secret),
            secret_hint=hint,
        )
        async with self._uow_factory() as uow:
            await uow.integrations.add(integration, encrypted_secret)
            await uow.commit()
        return IntegrationDTO.from_entity(integration)


class UpdateIntegration:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        cipher: SecretCipher,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._cipher = cipher
        self._auth = auth

    async def __call__(self, cmd: UpdateIntegrationCommand) -> IntegrationDTO:
        self._auth.require_admin(cmd.auth_token)
        raw_secret = cmd.secret.strip() if cmd.secret else ""
        update_secret = False
        new_encrypted: str | None = None
        new_has_secret: bool | None = None
        new_hint: str | None = None

        if cmd.clear_secret:
            update_secret = True
            new_encrypted = None
            new_has_secret = False
            new_hint = ""
        elif raw_secret:
            update_secret = True
            new_encrypted = self._cipher.encrypt(raw_secret)
            new_has_secret = True
            new_hint = self._cipher.mask(raw_secret)

        async with self._uow_factory() as uow:
            found = await uow.integrations.get_by_id(cmd.integration_id)
            if found is None:
                raise IntegrationNotFound(str(cmd.integration_id))
            integration, _ = found
            integration.update(
                name=cmd.name,
                is_enabled=cmd.is_enabled,
                auto_select=cmd.auto_select,
                dry_run=cmd.dry_run,
                caption_template=cmd.caption_template,
                config=dict(cmd.config) if cmd.config is not None else None,
                has_secret=new_has_secret,
                secret_hint=new_hint,
            )
            await uow.integrations.save(
                integration,
                encrypted_secret=new_encrypted,
                update_secret=update_secret,
            )
            await uow.commit()
        return IntegrationDTO.from_entity(integration)


class DeleteIntegration:
    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._auth = auth

    async def __call__(self, cmd: IntegrationIdCommand) -> None:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            deleted = await uow.integrations.delete(cmd.integration_id)
            if not deleted:
                raise IntegrationNotFound(str(cmd.integration_id))
            await uow.commit()


class TestIntegration:
    __test__ = False

    def __init__(
        self,
        uow_factory: IntegrationsUnitOfWorkFactory,
        cipher: SecretCipher,
        publisher: SocialPublisherPort,
        auth: IntegrationsAdminGuard,
    ) -> None:
        self._uow_factory = uow_factory
        self._cipher = cipher
        self._publisher = publisher
        self._auth = auth

    async def __call__(self, cmd: IntegrationIdCommand) -> IntegrationTestDTO:
        self._auth.require_admin(cmd.auth_token)
        async with self._uow_factory() as uow:
            found = await uow.integrations.get_by_id(cmd.integration_id)
        if found is None:
            raise IntegrationNotFound(str(cmd.integration_id))
        integration, encrypted = found
        plaintext_secret = self._cipher.decrypt(encrypted) if encrypted else None

        # Perform external network test OUTSIDE DB transaction.
        result = await self._publisher.test_connection(
            provider=integration.provider,
            dry_run=integration.dry_run,
            config=integration.config,
            secret=plaintext_secret,
        )
        checked_at = datetime.now(UTC)

        async with self._uow_factory() as uow:
            refreshed = await uow.integrations.get_by_id(cmd.integration_id)
            if refreshed is not None:
                entity, _ = refreshed
                entity.record_test(ok=result.ok, message=result.message, tested_at=checked_at)
                await uow.integrations.save(entity, encrypted_secret=None, update_secret=False)
                await uow.commit()

        return IntegrationTestDTO(
            integration_id=integration.id,
            ok=result.ok,
            message=result.message,
            checked_at=checked_at,
        )

from ups_kulka.modules.integrations.domain.entities import (
    Integration,
    ProviderType,
    PublicationSourceType,
    PublicationStatus,
    SocialPublication,
)
from ups_kulka.modules.integrations.infrastructure.tables import (
    IntegrationRow,
    SocialPublicationRow,
)


def integration_to_domain(row: IntegrationRow) -> Integration:
    return Integration(
        id=row.id,
        name=row.name,
        provider=ProviderType(row.provider),
        is_enabled=row.is_enabled,
        auto_select=row.auto_select,
        dry_run=row.dry_run,
        caption_template=row.caption_template,
        config=dict(row.config or {}),
        has_secret=bool(row.encrypted_secret),
        secret_hint=row.secret_hint,
        last_tested_at=row.last_tested_at,
        last_test_ok=row.last_test_ok,
        last_test_message=row.last_test_message,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def publication_to_domain(row: SocialPublicationRow) -> SocialPublication:
    return SocialPublication(
        id=row.id,
        integration_id=row.integration_id,
        integration_name=row.integration_name,
        provider=ProviderType(row.provider),
        source_type=PublicationSourceType(row.source_type),
        source_id=row.source_id,
        source_title=row.source_title,
        status=PublicationStatus(row.status),
        caption=row.caption,
        image_urls=tuple(row.image_urls or ()),
        external_id=row.external_id,
        external_url=row.external_url,
        error_message=row.error_message,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )

import uuid
from dataclasses import dataclass, field
from datetime import datetime

from ups_kulka.modules.integrations.domain.entities import (
    Integration,
    ProviderType,
    PublicationSourceType,
    PublicationStatus,
    SocialPublication,
)


@dataclass(frozen=True, slots=True)
class IntegrationDTO:
    id: uuid.UUID
    name: str
    provider: str
    is_enabled: bool
    auto_select: bool
    dry_run: bool
    caption_template: str
    config: dict[str, str]
    has_secret: bool
    secret_hint: str
    last_tested_at: datetime | None
    last_test_ok: bool | None
    last_test_message: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, entity: Integration) -> "IntegrationDTO":
        return cls(
            id=entity.id,
            name=entity.name,
            provider=entity.provider.value,
            is_enabled=entity.is_enabled,
            auto_select=entity.auto_select,
            dry_run=entity.dry_run,
            caption_template=entity.caption_template,
            config=dict(entity.config),
            has_secret=entity.has_secret,
            secret_hint=entity.secret_hint,
            last_tested_at=entity.last_tested_at,
            last_test_ok=entity.last_test_ok,
            last_test_message=entity.last_test_message,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )


@dataclass(frozen=True, slots=True)
class IntegrationTestDTO:
    integration_id: uuid.UUID
    ok: bool
    message: str
    checked_at: datetime


@dataclass(frozen=True, slots=True)
class SocialPublicationDTO:
    id: uuid.UUID
    integration_id: uuid.UUID | None
    integration_name: str
    provider: str
    source_type: str
    source_id: uuid.UUID
    source_title: str
    status: str
    caption: str
    image_urls: tuple[str, ...]
    external_id: str
    external_url: str
    error_message: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_entity(cls, pub: SocialPublication) -> "SocialPublicationDTO":
        return cls(
            id=pub.id,
            integration_id=pub.integration_id,
            integration_name=pub.integration_name,
            provider=pub.provider.value,
            source_type=pub.source_type.value,
            source_id=pub.source_id,
            source_title=pub.source_title,
            status=pub.status.value,
            caption=pub.caption,
            image_urls=pub.image_urls,
            external_id=pub.external_id,
            external_url=pub.external_url,
            error_message=pub.error_message,
            created_at=pub.created_at,
            updated_at=pub.updated_at,
        )


@dataclass(frozen=True, slots=True)
class SocialPublishBatchDTO:
    results: tuple[SocialPublicationDTO, ...]


@dataclass(frozen=True, slots=True)
class SocialContentSnapshot:
    source_type: PublicationSourceType
    source_id: uuid.UUID
    title: str
    description: str
    public_url: str
    image_urls: tuple[str, ...] = ()
    price_kopecks: int | None = None


@dataclass(frozen=True, slots=True)
class PublishRequest:
    integration_name: str
    provider: ProviderType
    dry_run: bool
    config: dict[str, str]
    secret: str | None
    source_type: PublicationSourceType
    source_id: uuid.UUID
    title: str
    caption: str
    public_url: str
    image_urls: tuple[str, ...]
    price_kopecks: int | None = None


@dataclass(frozen=True, slots=True)
class PublishResult:
    status: PublicationStatus
    external_id: str = ""
    external_url: str = ""
    error_message: str = ""


@dataclass(frozen=True, slots=True)
class TestConnectionResult:
    ok: bool
    message: str


@dataclass(frozen=True, slots=True)
class ListIntegrationsQuery:
    is_enabled: bool | None = None
    provider: str | None = None
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class IntegrationIdCommand:
    integration_id: uuid.UUID
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class CreateIntegrationCommand:
    name: str
    provider: str
    is_enabled: bool = True
    auto_select: bool = False
    dry_run: bool = False
    caption_template: str = ""
    config: dict[str, str] = field(default_factory=dict)
    secret: str | None = None
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateIntegrationCommand:
    integration_id: uuid.UUID
    name: str | None = None
    is_enabled: bool | None = None
    auto_select: bool | None = None
    dry_run: bool | None = None
    caption_template: str | None = None
    config: dict[str, str] | None = None
    secret: str | None = None
    clear_secret: bool = False
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class PublishToSocialsCommand:
    source_type: str
    source_id: uuid.UUID
    integration_ids: tuple[uuid.UUID, ...]
    caption_override: str | None = None
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class ListSocialPublicationsQuery:
    source_type: str | None = None
    source_id: uuid.UUID | None = None
    integration_id: uuid.UUID | None = None
    status: str | None = None
    limit: int = 24
    offset: int = 0
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class RetrySocialPublicationCommand:
    publication_id: uuid.UUID
    auth_token: str | None = None

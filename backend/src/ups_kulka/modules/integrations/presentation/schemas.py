import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from ups_kulka.modules.integrations.application.dto import (
    CreateIntegrationCommand,
    IntegrationDTO,
    IntegrationTestDTO,
    PublishToSocialsCommand,
    SocialPublicationDTO,
    SocialPublishBatchDTO,
    UpdateIntegrationCommand,
)
from ups_kulka.shared.application.pagination import Page


class IntegrationOut(BaseModel):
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
    def from_dto(cls, dto: IntegrationDTO) -> "IntegrationOut":
        return cls(
            id=dto.id,
            name=dto.name,
            provider=dto.provider,
            is_enabled=dto.is_enabled,
            auto_select=dto.auto_select,
            dry_run=dto.dry_run,
            caption_template=dto.caption_template,
            config=dto.config,
            has_secret=dto.has_secret,
            secret_hint=dto.secret_hint,
            last_tested_at=dto.last_tested_at,
            last_test_ok=dto.last_test_ok,
            last_test_message=dto.last_test_message,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class IntegrationCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    provider: str = Field(min_length=1, max_length=32)
    is_enabled: bool = True
    auto_select: bool = False
    dry_run: bool = False
    caption_template: str = Field(default="", max_length=2000)
    config: dict[str, str] = Field(default_factory=dict)
    secret: str | None = Field(default=None, max_length=2000)

    def to_command(self, auth_token: str | None) -> CreateIntegrationCommand:
        return CreateIntegrationCommand(
            name=self.name,
            provider=self.provider,
            is_enabled=self.is_enabled,
            auto_select=self.auto_select,
            dry_run=self.dry_run,
            caption_template=self.caption_template,
            config=self.config,
            secret=self.secret,
            auth_token=auth_token,
        )


class IntegrationUpdateIn(BaseModel):
    name: str | None = Field(default=None, max_length=120)
    is_enabled: bool | None = None
    auto_select: bool | None = None
    dry_run: bool | None = None
    caption_template: str | None = Field(default=None, max_length=2000)
    config: dict[str, str] | None = None
    secret: str | None = Field(default=None, max_length=2000)
    clear_secret: bool = False

    def to_command(
        self, integration_id: uuid.UUID, auth_token: str | None
    ) -> UpdateIntegrationCommand:
        return UpdateIntegrationCommand(
            integration_id=integration_id,
            name=self.name,
            is_enabled=self.is_enabled,
            auto_select=self.auto_select,
            dry_run=self.dry_run,
            caption_template=self.caption_template,
            config=self.config,
            secret=self.secret,
            clear_secret=self.clear_secret,
            auth_token=auth_token,
        )


class IntegrationTestOut(BaseModel):
    integration_id: uuid.UUID
    ok: bool
    message: str
    checked_at: datetime

    @classmethod
    def from_dto(cls, dto: IntegrationTestDTO) -> "IntegrationTestOut":
        return cls(
            integration_id=dto.integration_id,
            ok=dto.ok,
            message=dto.message,
            checked_at=dto.checked_at,
        )


class SocialPublicationOut(BaseModel):
    id: uuid.UUID
    integration_id: uuid.UUID | None
    integration_name: str
    provider: str
    source_type: str
    source_id: uuid.UUID
    source_title: str
    status: str
    caption: str
    image_urls: list[str]
    external_id: str
    external_url: str
    error_message: str
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_dto(cls, dto: SocialPublicationDTO) -> "SocialPublicationOut":
        return cls(
            id=dto.id,
            integration_id=dto.integration_id,
            integration_name=dto.integration_name,
            provider=dto.provider,
            source_type=dto.source_type,
            source_id=dto.source_id,
            source_title=dto.source_title,
            status=dto.status,
            caption=dto.caption,
            image_urls=list(dto.image_urls),
            external_id=dto.external_id,
            external_url=dto.external_url,
            error_message=dto.error_message,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class SocialPublicationPageOut(BaseModel):
    items: list[SocialPublicationOut]
    total: int
    limit: int
    offset: int

    @classmethod
    def from_page(cls, page: Page[SocialPublicationDTO]) -> "SocialPublicationPageOut":
        return cls(
            items=[SocialPublicationOut.from_dto(item) for item in page.items],
            total=page.total,
            limit=page.limit,
            offset=page.offset,
        )


class SocialPublishIn(BaseModel):
    source_type: str = Field(min_length=1, max_length=16)
    source_id: uuid.UUID
    integration_ids: list[uuid.UUID] = Field(min_length=1, max_length=20)
    caption_override: str | None = Field(default=None, max_length=4000)

    def to_command(self, auth_token: str | None) -> PublishToSocialsCommand:
        return PublishToSocialsCommand(
            source_type=self.source_type,
            source_id=self.source_id,
            integration_ids=tuple(self.integration_ids),
            caption_override=self.caption_override,
            auth_token=auth_token,
        )


class SocialPublishBatchOut(BaseModel):
    results: list[SocialPublicationOut]

    @classmethod
    def from_dto(cls, dto: SocialPublishBatchDTO) -> "SocialPublishBatchOut":
        return cls(results=[SocialPublicationOut.from_dto(r) for r in dto.results])

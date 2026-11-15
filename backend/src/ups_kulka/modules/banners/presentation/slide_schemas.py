"""HTTP schemas of the home slider (specs/018-home-slider)."""

import uuid
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from ups_kulka.modules.banners.application.dto import (
    AdminSlideDTO,
    CreateSlideCommand,
    HomeSlideDTO,
    ReorderSlidesCommand,
    UpdateSlideCommand,
)
from ups_kulka.modules.banners.presentation.schemas import BannerImageOut
from ups_kulka.shared.application.pagination import MAX_LIMIT, Page

ToneName = Literal["blush", "lavender", "peach", "sky", "cream"]


class HomeSlideOut(BaseModel):
    id: uuid.UUID
    eyebrow: str
    headline: str
    subtitle: str
    cta_label: str
    cta_url: str
    image: BannerImageOut
    image_mobile: BannerImageOut | None
    image_alt: str
    tone: str

    @classmethod
    def from_dto(cls, dto: HomeSlideDTO) -> "HomeSlideOut":
        return cls(
            id=dto.id,
            eyebrow=dto.eyebrow,
            headline=dto.headline,
            subtitle=dto.subtitle,
            cta_label=dto.cta_label,
            cta_url=dto.cta_url,
            image=BannerImageOut.from_dto(dto.image),
            image_mobile=BannerImageOut.from_dto(dto.image_mobile) if dto.image_mobile else None,
            image_alt=dto.image_alt,
            tone=dto.tone.value,
        )


class AdminSlideOut(BaseModel):
    id: uuid.UUID
    eyebrow: str
    headline: str
    subtitle: str
    cta_label: str
    cta_url: str
    media_id: uuid.UUID
    media_mobile_id: uuid.UUID | None
    image: BannerImageOut | None
    image_mobile: BannerImageOut | None
    image_alt: str
    tone: str
    position: int
    is_active: bool
    created_at: AwareDatetime
    updated_at: AwareDatetime

    @classmethod
    def from_dto(cls, dto: AdminSlideDTO) -> "AdminSlideOut":
        return cls(
            id=dto.id,
            eyebrow=dto.eyebrow,
            headline=dto.headline,
            subtitle=dto.subtitle,
            cta_label=dto.cta_label,
            cta_url=dto.cta_url,
            media_id=dto.media_id,
            media_mobile_id=dto.media_mobile_id,
            image=BannerImageOut.from_dto(dto.image) if dto.image else None,
            image_mobile=BannerImageOut.from_dto(dto.image_mobile) if dto.image_mobile else None,
            image_alt=dto.image_alt,
            tone=dto.tone.value,
            position=dto.position,
            is_active=dto.is_active,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
        )


class AdminSlidePageOut(BaseModel):
    items: list[AdminSlideOut]
    total: int
    limit: int
    offset: int

    @classmethod
    def from_page(cls, page: Page[AdminSlideDTO]) -> "AdminSlidePageOut":
        return cls(
            items=[AdminSlideOut.from_dto(item) for item in page.items],
            total=page.total,
            limit=page.limit,
            offset=page.offset,
        )


class SlideCreateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    headline: str
    media_id: uuid.UUID
    eyebrow: str = ""
    subtitle: str = ""
    cta_label: str = ""
    cta_url: str = ""
    media_mobile_id: uuid.UUID | None = None
    image_alt: str = ""
    tone: ToneName = "blush"
    is_active: bool = True

    def to_command(self, auth_token: str | None) -> CreateSlideCommand:
        return CreateSlideCommand(**self.model_dump(), auth_token=auth_token)


class SlideUpdateIn(BaseModel):
    """PATCH body: only the fields that are sent change (null clears the mobile photo)."""

    model_config = ConfigDict(extra="forbid")

    headline: str | None = None
    media_id: uuid.UUID | None = None
    eyebrow: str | None = None
    subtitle: str | None = None
    cta_label: str | None = None
    cta_url: str | None = None
    media_mobile_id: uuid.UUID | None = None
    image_alt: str | None = None
    tone: ToneName | None = None
    is_active: bool | None = None

    def to_command(self, slide_id: uuid.UUID, auth_token: str | None) -> UpdateSlideCommand:
        sent = self.model_dump(exclude_unset=True)
        changes = {k: v for k, v in sent.items() if v is not None or k == "media_mobile_id"}
        return UpdateSlideCommand(slide_id=slide_id, changes=changes, auth_token=auth_token)


class SlideReorderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[uuid.UUID] = Field(max_length=MAX_LIMIT)

    def to_command(self, auth_token: str | None) -> ReorderSlidesCommand:
        return ReorderSlidesCommand(ids=tuple(self.ids), auth_token=auth_token)

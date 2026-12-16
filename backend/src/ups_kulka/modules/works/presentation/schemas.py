import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from ups_kulka.modules.works.application.dto import (
    CreateWorkCommand,
    UpdateWorkCommand,
    WorkDTO,
    WorkImageDTO,
    WorkProductRefDTO,
)
from ups_kulka.shared.application.pagination import Page


class WorkImageOut(BaseModel):
    media_id: uuid.UUID
    position: int
    url_prefix: str
    blur_data_url: str
    width: int
    height: int
    variants: dict[str, str]

    @classmethod
    def from_dto(cls, dto: WorkImageDTO) -> "WorkImageOut":
        return cls(
            media_id=dto.media_id,
            position=dto.position,
            url_prefix=dto.url_prefix,
            blur_data_url=dto.blur_data_url,
            width=dto.width,
            height=dto.height,
            variants=dto.variants,
        )


class WorkProductRefOut(BaseModel):
    id: uuid.UUID
    slug: str
    name: str
    price_kopecks: int
    is_active: bool
    cover_image: WorkImageOut | None = None

    @classmethod
    def from_dto(cls, dto: WorkProductRefDTO) -> "WorkProductRefOut":
        return cls(
            id=dto.id,
            slug=dto.slug,
            name=dto.name,
            price_kopecks=dto.price_kopecks,
            is_active=dto.is_active,
            cover_image=WorkImageOut.from_dto(dto.cover_image) if dto.cover_image else None,
        )


class WorkOut(BaseModel):
    id: uuid.UUID
    slug: str
    title: str
    description: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    images: list[WorkImageOut]
    products: list[WorkProductRefOut]

    @classmethod
    def from_dto(cls, dto: WorkDTO) -> "WorkOut":
        return cls(
            id=dto.id,
            slug=dto.slug,
            title=dto.title,
            description=dto.description,
            is_active=dto.is_active,
            created_at=dto.created_at,
            updated_at=dto.updated_at,
            images=[WorkImageOut.from_dto(img) for img in dto.images],
            products=[WorkProductRefOut.from_dto(p) for p in dto.products],
        )


class WorkPageOut(BaseModel):
    items: list[WorkOut]
    total: int
    limit: int
    offset: int

    @classmethod
    def from_page(cls, page: Page[WorkDTO]) -> "WorkPageOut":
        return cls(
            items=[WorkOut.from_dto(item) for item in page.items],
            total=page.total,
            limit=page.limit,
            offset=page.offset,
        )


class WorkCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    slug: str | None = Field(default=None, max_length=140)
    is_active: bool = True
    media_ids: list[uuid.UUID] = Field(default_factory=list, max_length=10)
    product_ids: list[uuid.UUID] = Field(default_factory=list, max_length=20)

    def to_command(self, auth_token: str | None) -> CreateWorkCommand:
        return CreateWorkCommand(
            title=self.title,
            description=self.description,
            slug=self.slug,
            is_active=self.is_active,
            media_ids=tuple(self.media_ids),
            product_ids=tuple(self.product_ids),
            auth_token=auth_token,
        )


class WorkUpdateIn(BaseModel):
    title: str | None = Field(default=None, max_length=160)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool | None = None
    media_ids: list[uuid.UUID] | None = Field(default=None, max_length=10)
    product_ids: list[uuid.UUID] | None = Field(default=None, max_length=20)

    def to_command(self, work_id: uuid.UUID, auth_token: str | None) -> UpdateWorkCommand:
        return UpdateWorkCommand(
            work_id=work_id,
            title=self.title,
            description=self.description,
            is_active=self.is_active,
            media_ids=tuple(self.media_ids) if self.media_ids is not None else None,
            product_ids=tuple(self.product_ids) if self.product_ids is not None else None,
            auth_token=auth_token,
        )

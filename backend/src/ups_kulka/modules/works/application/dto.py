import uuid
from dataclasses import dataclass, field
from datetime import datetime

from ups_kulka.modules.works.domain.entities import Work, WorkImage


@dataclass(frozen=True, slots=True)
class WorkImageDTO:
    media_id: uuid.UUID
    position: int
    url_prefix: str
    blur_data_url: str
    width: int
    height: int
    variants: dict[str, str]

    @classmethod
    def from_entity(cls, img: WorkImage) -> "WorkImageDTO":
        return cls(
            media_id=img.media_id,
            position=img.position,
            url_prefix=img.url_prefix,
            blur_data_url=img.blur_data_url,
            width=img.width,
            height=img.height,
            variants=img.variants,
        )


@dataclass(frozen=True, slots=True)
class WorkProductRefDTO:
    id: uuid.UUID
    slug: str
    name: str
    price_kopecks: int
    is_active: bool
    cover_image: WorkImageDTO | None = None


@dataclass(frozen=True, slots=True)
class WorkDTO:
    id: uuid.UUID
    slug: str
    title: str
    description: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    images: tuple[WorkImageDTO, ...] = field(default_factory=tuple)
    products: tuple[WorkProductRefDTO, ...] = field(default_factory=tuple)

    @classmethod
    def from_entity(
        cls,
        work: Work,
        product_map: dict[uuid.UUID, WorkProductRefDTO],
        *,
        only_active_products: bool = False,
    ) -> "WorkDTO":
        linked: list[WorkProductRefDTO] = []
        for pid in work.product_ids:
            ref = product_map.get(pid)
            if ref is None:
                continue
            if only_active_products and not ref.is_active:
                continue
            linked.append(ref)
        return cls(
            id=work.id,
            slug=work.slug,
            title=work.title,
            description=work.description,
            is_active=work.is_active,
            created_at=work.created_at,
            updated_at=work.updated_at,
            images=tuple(WorkImageDTO.from_entity(img) for img in work.images),
            products=tuple(linked),
        )


@dataclass(frozen=True, slots=True)
class WorkForSocial:
    """Snapshot exported via WorksFacade to the social integrations module."""

    id: uuid.UUID
    slug: str
    title: str
    description: str
    is_active: bool
    image_prefixes: tuple[str, ...] = ()
    product_names: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CreateWorkCommand:
    title: str
    description: str = ""
    slug: str | None = None
    is_active: bool = True
    media_ids: tuple[uuid.UUID, ...] = ()
    product_ids: tuple[uuid.UUID, ...] = ()
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class UpdateWorkCommand:
    work_id: uuid.UUID
    title: str | None = None
    description: str | None = None
    is_active: bool | None = None
    media_ids: tuple[uuid.UUID, ...] | None = None
    product_ids: tuple[uuid.UUID, ...] | None = None
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class WorkIdCommand:
    work_id: uuid.UUID
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class ListAdminWorksQuery:
    q: str | None = None
    is_active: bool | None = None
    product_id: uuid.UUID | None = None
    limit: int = 24
    offset: int = 0
    auth_token: str | None = None


@dataclass(frozen=True, slots=True)
class ListPublicWorksQuery:
    product_slug: str | None = None
    limit: int = 24
    offset: int = 0


@dataclass(frozen=True, slots=True)
class ListWorksByProductQuery:
    product_slug: str
    limit: int = 12

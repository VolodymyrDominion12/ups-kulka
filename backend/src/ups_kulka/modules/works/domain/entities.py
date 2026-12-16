"""Domain entities and invariants for 'Наші роботи' (specs/021-our-works)."""

import re
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from ups_kulka.modules.works.domain.errors import InvalidWork
from ups_kulka.shared.domain.transliteration import to_slug

MAX_TITLE_LENGTH = 160
MAX_DESCRIPTION_LENGTH = 2000
MAX_IMAGES_PER_WORK = 10
MAX_PRODUCTS_PER_WORK = 20
DEFAULT_PRODUCT_WORKS_LIMIT = 12
STANDARD_IMAGE_WIDTHS = (320, 640, 960, 1280)
_SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def work_slug_base(title: str) -> str:
    raw = to_slug(title)
    if len(raw) < 3:
        raw = f"robota-{raw}" if raw else "robota"
    return raw[:120].strip("-")


def validate_work_slug(slug: str) -> str:
    clean = slug.strip().lower()
    if not 3 <= len(clean) <= 140 or not _SLUG_RE.fullmatch(clean):
        raise InvalidWork("Некоректний URL-слаг роботи: використовуйте латиницю, цифри та дефіс")
    return clean


@dataclass(frozen=True, slots=True)
class WorkImage:
    media_id: uuid.UUID
    position: int
    url_prefix: str
    blur_data_url: str
    width: int
    height: int

    @property
    def variants(self) -> dict[str, str]:
        result = {f"{w}w": f"{self.url_prefix}/{w}w.webp" for w in STANDARD_IMAGE_WIDTHS}
        result["original"] = f"{self.url_prefix}/original.webp"
        return result


@dataclass(slots=True)
class Work:
    id: uuid.UUID
    slug: str
    title: str
    description: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    images: tuple[WorkImage, ...] = field(default_factory=tuple)
    product_ids: tuple[uuid.UUID, ...] = field(default_factory=tuple)

    @classmethod
    def create(
        cls,
        *,
        slug: str,
        title: str,
        description: str = "",
        is_active: bool = True,
        images: tuple[WorkImage, ...] = (),
        product_ids: tuple[uuid.UUID, ...] = (),
    ) -> "Work":
        clean_slug = validate_work_slug(slug)
        clean_title, clean_desc, deduped_products = _validate_fields(
            title=title,
            description=description,
            images=images,
            product_ids=product_ids,
        )
        now = datetime.now(UTC)
        return cls(
            id=uuid.uuid4(),
            slug=clean_slug,
            title=clean_title,
            description=clean_desc,
            is_active=is_active,
            created_at=now,
            updated_at=now,
            images=images,
            product_ids=deduped_products,
        )

    def update(
        self,
        *,
        title: str | None = None,
        description: str | None = None,
        is_active: bool | None = None,
        images: tuple[WorkImage, ...] | None = None,
        product_ids: tuple[uuid.UUID, ...] | None = None,
    ) -> None:
        new_title = self.title if title is None else title
        new_desc = self.description if description is None else description
        new_images = self.images if images is None else images
        new_products = self.product_ids if product_ids is None else product_ids

        clean_title, clean_desc, deduped_products = _validate_fields(
            title=new_title,
            description=new_desc,
            images=new_images,
            product_ids=new_products,
        )
        self.title = clean_title
        self.description = clean_desc
        if is_active is not None:
            self.is_active = is_active
        self.images = new_images
        self.product_ids = deduped_products
        self.updated_at = datetime.now(UTC)


def _validate_fields(
    *,
    title: str,
    description: str,
    images: tuple[WorkImage, ...],
    product_ids: tuple[uuid.UUID, ...],
) -> tuple[str, str, tuple[uuid.UUID, ...]]:
    clean_title = title.strip()
    if not clean_title:
        raise InvalidWork("Назва роботи не може бути порожньою")
    if len(clean_title) > MAX_TITLE_LENGTH:
        raise InvalidWork(f"Назва роботи не може бути довшою за {MAX_TITLE_LENGTH} символів")
    clean_desc = description.strip()
    if len(clean_desc) > MAX_DESCRIPTION_LENGTH:
        raise InvalidWork(f"Опис роботи не може бути довшим за {MAX_DESCRIPTION_LENGTH} символів")
    if not images:
        raise InvalidWork("Додайте хоча б одне фото до роботи")
    if len(images) > MAX_IMAGES_PER_WORK:
        raise InvalidWork(f"До однієї роботи можна додати щонайбільше {MAX_IMAGES_PER_WORK} фото")
    deduped_products = tuple(dict.fromkeys(product_ids))
    if len(deduped_products) > MAX_PRODUCTS_PER_WORK:
        raise InvalidWork(
            f"До однієї роботи можна прив'язати щонайбільше {MAX_PRODUCTS_PER_WORK} товарів"
        )
    return clean_title, clean_desc, deduped_products

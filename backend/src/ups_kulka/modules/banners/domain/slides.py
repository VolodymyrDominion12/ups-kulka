"""Evergreen slides of the home slider (specs/018-home-slider).

Unlike holiday campaigns (``BannerCampaign``) a slide has no schedule: the admin keeps a
short ordered list ("Для неї", "Для закоханих", ...) and switches slides on and off.
"""

import uuid
from dataclasses import dataclass, fields, replace
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from ups_kulka.modules.banners.domain.entities import (
    MAX_HEADLINE_LENGTH,
    MAX_LABEL_LENGTH,
    MAX_SUBTITLE_LENGTH,
    is_safe_link,
)
from ups_kulka.modules.banners.domain.errors import (
    BannerImageRequired,
    InvalidBannerLink,
    InvalidBannerText,
)

MAX_EYEBROW_LENGTH = 40
MAX_ALT_LENGTH = 255
MAX_ACTIVE_SLIDES = 8


class SlideTone(StrEnum):
    """Soft colour presets of a slide (no free-form CSS from the admin)."""

    BLUSH = "blush"
    LAVENDER = "lavender"
    PEACH = "peach"
    SKY = "sky"
    CREAM = "cream"


@dataclass(frozen=True, slots=True)
class HomeSlide:
    id: uuid.UUID
    eyebrow: str
    headline: str
    subtitle: str
    cta_label: str
    cta_url: str
    media_id: uuid.UUID
    media_mobile_id: uuid.UUID | None
    image_alt: str
    tone: SlideTone
    position: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @classmethod
    def create(
        cls,
        *,
        headline: str,
        media_id: uuid.UUID | None,
        eyebrow: str = "",
        subtitle: str = "",
        cta_label: str = "",
        cta_url: str = "",
        media_mobile_id: uuid.UUID | None = None,
        image_alt: str = "",
        tone: SlideTone = SlideTone.BLUSH,
        position: int = 0,
        is_active: bool = True,
        slide_id: uuid.UUID | None = None,
    ) -> "HomeSlide":
        clean = {
            "eyebrow": eyebrow.strip(),
            "headline": headline.strip(),
            "subtitle": subtitle.strip(),
            "cta_label": cta_label.strip(),
            "cta_url": cta_url.strip(),
            "image_alt": image_alt.strip(),
        }
        if not clean["headline"]:
            raise InvalidBannerText("Заголовок слайда обов'язковий")
        limits = {
            "eyebrow": MAX_EYEBROW_LENGTH,
            "headline": MAX_HEADLINE_LENGTH,
            "subtitle": MAX_SUBTITLE_LENGTH,
            "cta_label": MAX_LABEL_LENGTH,
            "image_alt": MAX_ALT_LENGTH,
        }
        if any(len(clean[name]) > limit for name, limit in limits.items()):
            raise InvalidBannerText("Занадто довгий текст слайда")
        if media_id is None:
            raise BannerImageRequired
        if bool(clean["cta_label"]) != bool(clean["cta_url"]):
            raise InvalidBannerLink
        if clean["cta_url"] and not is_safe_link(clean["cta_url"]):
            raise InvalidBannerLink
        if position < 0:
            raise InvalidBannerText("Позиція слайда не може бути відʼємною")

        now = datetime.now(UTC)
        return cls(
            id=slide_id or uuid.uuid4(),
            media_id=media_id,
            media_mobile_id=media_mobile_id,
            tone=tone,
            position=position,
            is_active=is_active,
            created_at=now,
            updated_at=now,
            **clean,
        )

    def revise(self, **changes: Any) -> "HomeSlide":
        """A copy with ``changes`` applied, validated by the same rules as ``create``."""
        values: dict[str, Any] = {  # Any: heterogeneous field values, validated in ``create``
            f.name: getattr(self, f.name)
            for f in fields(self)
            if f.name not in {"id", "created_at", "updated_at"}
        }
        unknown = set(changes) - set(values)
        if unknown:
            raise ValueError(f"Unknown slide fields: {sorted(unknown)}")
        values.update(changes)
        revised = HomeSlide.create(slide_id=self.id, **values)
        return replace(revised, created_at=self.created_at)

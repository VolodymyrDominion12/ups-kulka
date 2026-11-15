"""Starter slides for the home slider from the old site's title photos (specs/018-home-slider).

Idempotent: does nothing when the slider already has slides. Photos are downloaded from
oops.kylka.shop and go through the usual media pipeline (WebP variants, blur placeholder).
Everything stays editable in the admin («Банери» → «Слайдер головної»).

Usage:
    uv run python scripts/seed_home_slides.py
"""

import asyncio
import sys
import urllib.request
from dataclasses import dataclass

from ups_kulka.container import Container
from ups_kulka.modules.banners.application.dto import CreateSlideCommand, ListSlidesQuery
from ups_kulka.modules.banners.application.use_cases.home_slides import CreateSlide, ListSlides

OLD_SITE = "https://oops.kylka.shop/img"


@dataclass(frozen=True)
class StarterSlide:
    photo: str
    eyebrow: str
    headline: str
    subtitle: str
    cta_label: str
    cta_url: str
    tone: str
    image_alt: str


STARTER_SLIDES = (
    StarterSlide(
        photo="t4.jpg",
        eyebrow="Для неї",
        headline="Подарунок, від якого *розквітає* усмішка",
        subtitle="Ніжні букети з кульок, серця й коробки-сюрпризи для коханої, мами чи подруги.",
        cta_label="Обрати для неї",
        cta_url="/kulky/dlia-nei",
        tone="blush",
        image_alt="Рожеві кульки-серця несуть подарунковий пакет",
    ),
    StarterSlide(
        photo="t6.jpg",
        eyebrow="Для закоханих",
        headline="Скажіть «кохаю» *мовою кульок*",
        subtitle="Серця, написи й композиції, щоб сказати головне без зайвих слів.",
        cta_label="Для закоханих",
        cta_url="/kulky/dlia-zakokhanykh",
        tone="peach",
        image_alt="Рожеві кульки-серця в ніжному небі",
    ),
    StarterSlide(
        photo="t3.jpg",
        eyebrow="День народження",
        headline="Свято починається з *оберемка* кульок",
        subtitle="Фонтани, цифри й кульки з написом — підберемо під вік, колір і настрій.",
        cta_label="Обрати до свята",
        cta_url="/kulky/den-narodzhennia",
        tone="lavender",
        image_alt="Святковий торт зі свічками серед пастельних кульок",
    ),
    StarterSlide(
        photo="t5.jpg",
        eyebrow="На виписку",
        headline="Зустрічаємо *найменше* диво",
        subtitle="Ніжні композиції на виписку з пологового: блакитні, рожеві чи пастельні.",
        cta_label="Кульки на виписку",
        cta_url="/kulky/vypyska",
        tone="sky",
        image_alt="Блакитні й рожеві кульки з конфетті в небі",
    ),
    StarterSlide(
        photo="t2.jpg",
        eyebrow="Збери сам",
        headline="Ваш *ідеальний* пастельний мікс",
        subtitle="Оберіть кульки поштучно — кольори, розміри й форми, які подобаються саме вам.",
        cta_label="Зібрати свій букет",
        cta_url="/kulky/zbery-sam",
        tone="cream",
        image_alt="Стіна з пастельних кульок",
    ),
)


def download(name: str) -> bytes:
    request = urllib.request.Request(  # noqa: S310 - fixed https host
        f"{OLD_SITE}/{name}", headers={"User-Agent": "ups-kulka-seed/1.0"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - fixed https host
        data: bytes = response.read()
        return data


async def run() -> int:
    container = Container()
    out = sys.stdout
    uow_factory = container.banners.uow
    media_lookup = container.banners.media_lookup()
    try:
        existing = await ListSlides(uow_factory, media_lookup)(ListSlidesQuery(limit=1))
        if existing.total:
            out.write(f"slider already has {existing.total} slide(s): nothing to do\n")
            return 0
        media = container.media.facade()
        create = CreateSlide(uow_factory, media_lookup)
        for starter in STARTER_SLIDES:
            content = await asyncio.to_thread(download, starter.photo)
            asset = await media.import_photo(starter.photo, content)
            await create(
                CreateSlideCommand(
                    headline=starter.headline,
                    media_id=asset.id,
                    eyebrow=starter.eyebrow,
                    subtitle=starter.subtitle,
                    cta_label=starter.cta_label,
                    cta_url=starter.cta_url,
                    image_alt=starter.image_alt,
                    tone=starter.tone,
                )
            )
            out.write(f"slide «{starter.eyebrow}» created\n")
        return 0
    finally:
        await container.engine().dispose()


if __name__ == "__main__":
    raise SystemExit(asyncio.run(run()))

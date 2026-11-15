"""Home slider: domain rules and use cases with in-memory fakes (specs/018-home-slider)."""

import uuid

import pytest

from tests.fakes.banners import IMAGE, FakeAdminGuard, FakeBannerUow, FakeMediaLookup
from ups_kulka.modules.banners.application.dto import (
    CreateSlideCommand,
    ListSlidesQuery,
    ReorderSlidesCommand,
    SlideIdCommand,
    UpdateSlideCommand,
)
from ups_kulka.modules.banners.application.use_cases.home_slides import (
    CreateSlide,
    DeleteSlide,
    GetHomeSlides,
    ListSlides,
    ReorderSlides,
    UpdateSlide,
)
from ups_kulka.modules.banners.domain.errors import (
    BannerImageNotFound,
    BannerImageRequired,
    InvalidBannerLink,
    InvalidBannerText,
    InvalidSlideOrder,
    SlideNotFound,
)
from ups_kulka.modules.banners.domain.slides import MAX_ACTIVE_SLIDES, HomeSlide, SlideTone
from ups_kulka.shared.domain.errors import UnauthorizedError

PHOTO = uuid.uuid4()
MOBILE = uuid.uuid4()


def _slide(**overrides: object) -> HomeSlide:
    params: dict[str, object] = {"headline": "Для неї", "media_id": PHOTO}
    params.update(overrides)
    return HomeSlide.create(**params)  # type: ignore[arg-type]


class Env:
    def __init__(self, slides: list[HomeSlide] | None = None) -> None:
        self.store = {s.id: s for s in slides or []}
        self.uow = FakeBannerUow({}, self.store)
        self.media = FakeMediaLookup({PHOTO: IMAGE, MOBILE: IMAGE})
        self.auth = FakeAdminGuard()

    def factory(self) -> FakeBannerUow:
        return self.uow

    def build[T](self, cls: type[T]) -> T:
        return cls(self.factory, self.media, self.auth)  # type: ignore[call-arg]


# ---------- domain ----------


def test_create_trims_and_defaults() -> None:
    slide = _slide(headline="  Кульки, що *закохують*  ", eyebrow=" Для неї ")
    assert slide.headline == "Кульки, що *закохують*"
    assert slide.eyebrow == "Для неї"
    assert slide.tone is SlideTone.BLUSH
    assert slide.is_active is True


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"headline": "   "}, InvalidBannerText),
        ({"headline": "x" * 121}, InvalidBannerText),
        ({"eyebrow": "x" * 41}, InvalidBannerText),
        ({"subtitle": "x" * 301}, InvalidBannerText),
        ({"position": -1}, InvalidBannerText),
        ({"media_id": None}, BannerImageRequired),
        ({"cta_label": "Обрати"}, InvalidBannerLink),
        ({"cta_url": "/kulky"}, InvalidBannerLink),
        ({"cta_label": "Обрати", "cta_url": "javascript:alert(1)"}, InvalidBannerLink),
        ({"cta_label": "Обрати", "cta_url": "//evil.example"}, InvalidBannerLink),
    ],
)
def test_create_rejects_invalid(overrides: dict[str, object], error: type[Exception]) -> None:
    with pytest.raises(error):
        _slide(**overrides)


def test_revise_keeps_identity_and_validates() -> None:
    slide = _slide()
    revised = slide.revise(headline="Нове", is_active=False)
    assert revised.id == slide.id
    assert revised.created_at == slide.created_at
    assert revised.is_active is False
    with pytest.raises(InvalidBannerText):
        slide.revise(headline="")
    with pytest.raises(ValueError, match="Unknown"):
        slide.revise(colour="red")


# ---------- storefront ----------


async def test_home_slides_active_in_order_and_skip_missing_photo() -> None:
    lost = uuid.uuid4()
    env = Env(
        [
            _slide(headline="second", position=1),
            _slide(headline="first", position=0, media_mobile_id=MOBILE),
            _slide(headline="off", position=2, is_active=False),
            _slide(headline="no photo", position=3, media_id=lost),
        ]
    )
    slides = await GetHomeSlides(env.factory, env.media)()
    assert [s.headline for s in slides] == ["first", "second"]
    assert slides[0].image_mobile == IMAGE
    assert env.media.calls == 1  # one batch lookup, no N+1


async def test_home_slides_limit_and_empty() -> None:
    env = Env([_slide(position=i) for i in range(MAX_ACTIVE_SLIDES + 3)])
    assert len(await GetHomeSlides(env.factory, env.media)()) == MAX_ACTIVE_SLIDES
    empty = Env()
    assert await GetHomeSlides(empty.factory, empty.media)() == []
    assert empty.media.calls == 0


# ---------- admin ----------


async def test_create_appends_to_the_end() -> None:
    env = Env([_slide(position=4)])
    created = await env.build(CreateSlide)(
        CreateSlideCommand(
            headline="Для закоханих",
            media_id=PHOTO,
            tone="lavender",
            cta_label="Обрати",
            cta_url="/kulky/dlia-zakokhanykh",
            auth_token="good",
        )
    )
    assert created.position == 5
    assert created.tone is SlideTone.LAVENDER
    assert created.image == IMAGE
    assert env.uow.committed


async def test_create_checks_photo_exists_and_auth() -> None:
    env = Env()
    with pytest.raises(BannerImageNotFound):
        await env.build(CreateSlide)(
            CreateSlideCommand(headline="x", media_id=uuid.uuid4(), auth_token="good")
        )
    with pytest.raises(UnauthorizedError):
        await env.build(CreateSlide)(CreateSlideCommand(headline="x", media_id=PHOTO))
    assert env.store == {}


async def test_update_patches_fields() -> None:
    slide = _slide(media_mobile_id=MOBILE)
    env = Env([slide])
    updated = await env.build(UpdateSlide)(
        UpdateSlideCommand(
            slide_id=slide.id,
            changes={"is_active": False, "tone": "peach", "media_mobile_id": None},
            auth_token="good",
        )
    )
    assert updated.is_active is False
    assert updated.tone is SlideTone.PEACH
    assert updated.media_mobile_id is None
    with pytest.raises(BannerImageNotFound):
        await env.build(UpdateSlide)(
            UpdateSlideCommand(slide.id, {"media_id": uuid.uuid4()}, auth_token="good")
        )
    with pytest.raises(SlideNotFound):
        await env.build(UpdateSlide)(UpdateSlideCommand(uuid.uuid4(), {}, auth_token="good"))


async def test_list_and_reorder() -> None:
    a, b, c = (_slide(headline=n, position=i) for i, n in enumerate("abc"))
    env = Env([a, b, c])
    result = await env.build(ReorderSlides)(
        ReorderSlidesCommand(ids=(c.id, a.id, b.id), auth_token="good")
    )
    assert [s.headline for s in result] == ["c", "a", "b"]
    page = await env.build(ListSlides)(ListSlidesQuery(auth_token="good"))
    assert [s.position for s in page.items] == [0, 1, 2]
    assert page.total == 3


@pytest.mark.parametrize("bad", ["missing", "duplicate", "unknown"])
async def test_reorder_needs_every_slide_once(bad: str) -> None:
    a, b = _slide(position=0), _slide(position=1)
    env = Env([a, b])
    ids = {
        "missing": (a.id,),
        "duplicate": (a.id, a.id, b.id),
        "unknown": (a.id, b.id, uuid.uuid4()),
    }[bad]
    with pytest.raises(InvalidSlideOrder):
        await env.build(ReorderSlides)(ReorderSlidesCommand(ids=ids, auth_token="good"))


async def test_delete() -> None:
    slide = _slide()
    env = Env([slide])
    await env.build(DeleteSlide)(SlideIdCommand(slide.id, "good"))
    assert env.store == {}
    with pytest.raises(SlideNotFound):
        await env.build(DeleteSlide)(SlideIdCommand(slide.id, "good"))

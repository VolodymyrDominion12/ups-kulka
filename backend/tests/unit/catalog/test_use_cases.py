import uuid
from dataclasses import replace

import pytest

from tests.fakes.banners import FakeAdminGuard
from tests.fakes.catalog import FakeCatalogUnitOfWork
from ups_kulka.modules.catalog.application.dto import (
    CreateProductCommand,
    CreateTagCommand,
    ListProductsQuery,
)
from ups_kulka.modules.catalog.application.public import CatalogFacade
from ups_kulka.modules.catalog.application.use_cases.create_product import CreateProduct
from ups_kulka.modules.catalog.application.use_cases.create_tag import CreateTag
from ups_kulka.modules.catalog.application.use_cases.get_product import GetProduct
from ups_kulka.modules.catalog.application.use_cases.list_products import ListProducts
from ups_kulka.modules.catalog.application.use_cases.list_related_products import (
    ListRelatedProducts,
)
from ups_kulka.modules.catalog.domain.errors import (
    InvalidTag,
    ProductNotFound,
    SlugAlreadyTaken,
    TagSlugAlreadyTaken,
    UnknownTags,
)
from ups_kulka.shared.application.pagination import InvalidPage
from ups_kulka.shared.domain.errors import UnauthorizedError


@pytest.fixture
def uow() -> FakeCatalogUnitOfWork:
    return FakeCatalogUnitOfWork()


async def _tag(uow: FakeCatalogUnitOfWork, slug: str, group: str = "recipient") -> None:
    await CreateTag(uow)(CreateTagCommand(group=group, slug=slug, name=slug))


def _cmd(slug: str = "rozhevyi-shyk", tags: tuple[str, ...] = ()) -> CreateProductCommand:
    return CreateProductCommand(
        slug=slug, name="Рожевий шик", description="", price_kopecks=141000, tag_slugs=tags
    )


async def test_create_product_with_tags(uow: FakeCatalogUnitOfWork) -> None:
    await _tag(uow, "dlia-divchynky")
    await _tag(uow, "pastelni", group="color")

    dto = await CreateProduct(uow)(_cmd(tags=("pastelni", "dlia-divchynky", "pastelni")))

    assert dto.slug == "rozhevyi-shyk"
    assert dto.price_kopecks == 141000
    assert {t.slug for t in dto.tags} == {"dlia-divchynky", "pastelni"}
    assert "rozhevyi-shyk" in uow.committed_products


async def test_create_product_duplicate_slug(uow: FakeCatalogUnitOfWork) -> None:
    await CreateProduct(uow)(_cmd())
    with pytest.raises(SlugAlreadyTaken):
        await CreateProduct(uow)(_cmd())


async def test_create_product_unknown_tags_not_saved(uow: FakeCatalogUnitOfWork) -> None:
    with pytest.raises(UnknownTags) as exc_info:
        await CreateProduct(uow)(_cmd(tags=("nema-takoho",)))
    assert exc_info.value.slugs == ["nema-takoho"]
    assert uow.committed_products == {}


async def test_get_product_hides_inactive(uow: FakeCatalogUnitOfWork) -> None:
    await CreateProduct(uow)(_cmd())
    uow.committed_products["rozhevyi-shyk"].deactivate()
    with pytest.raises(ProductNotFound):
        await GetProduct(uow)("rozhevyi-shyk")


async def test_get_product_not_found(uow: FakeCatalogUnitOfWork) -> None:
    with pytest.raises(ProductNotFound):
        await GetProduct(uow)("nema-takoho")


async def test_list_products_filters_by_tag_and_paginates(uow: FakeCatalogUnitOfWork) -> None:
    await _tag(uow, "dlia-divchynky")
    for i in range(5):
        await CreateProduct(uow)(_cmd(slug=f"girl-{i}", tags=("dlia-divchynky",)))
    await CreateProduct(uow)(_cmd(slug="untagged"))

    page = await ListProducts(uow)(ListProductsQuery(tag_slug="dlia-divchynky", limit=2))

    assert page.total == 5
    assert len(page.items) == 2
    assert all(any(t.slug == "dlia-divchynky" for t in p.tags) for p in page.items)


async def test_list_products_rejects_too_big_limit(uow: FakeCatalogUnitOfWork) -> None:
    with pytest.raises(InvalidPage):
        await ListProducts(uow)(ListProductsQuery(limit=101))


async def test_create_tag_rejects_unknown_group(uow: FakeCatalogUnitOfWork) -> None:
    with pytest.raises(InvalidTag):
        await CreateTag(uow)(CreateTagCommand(group="planet", slug="mars", name="Марс"))


async def test_create_tag_duplicate(uow: FakeCatalogUnitOfWork) -> None:
    await _tag(uow, "pastelni", group="color")
    with pytest.raises(TagSlugAlreadyTaken):
        await _tag(uow, "pastelni", group="color")


async def test_list_products_sorts_by_price(uow: FakeCatalogUnitOfWork) -> None:
    for slug, price in (("a-cheap", 10000), ("b-mid", 50000), ("c-expensive", 90000)):
        await CreateProduct(uow)(
            CreateProductCommand(slug=slug, name=slug, description="", price_kopecks=price)
        )

    asc = await ListProducts(uow)(ListProductsQuery(sort="price_asc", limit=10))
    assert [p.price_kopecks for p in asc.items] == [10000, 50000, 90000]

    desc = await ListProducts(uow)(ListProductsQuery(sort="price_desc", limit=10))
    assert [p.price_kopecks for p in desc.items] == [90000, 50000, 10000]


async def test_list_products_search_matches_name_and_description(
    uow: FakeCatalogUnitOfWork,
) -> None:
    await CreateProduct(uow)(
        CreateProductCommand(slug="yedynorih", name="Єдиноріг", description="", price_kopecks=10000)
    )
    await CreateProduct(uow)(
        CreateProductCommand(slug="sertse", name="Серце", description="", price_kopecks=10000)
    )
    await CreateProduct(uow)(
        CreateProductCommand(
            slug="tsyfra-5", name="Цифра 5", description="з єдинорігом", price_kopecks=10000
        )
    )

    page = await ListProducts(uow)(ListProductsQuery(q="єдиноріг", limit=10))

    assert {p.slug for p in page.items} == {"yedynorih", "tsyfra-5"}


async def test_list_products_filters_on_sale(uow: FakeCatalogUnitOfWork) -> None:
    await CreateProduct(uow)(
        CreateProductCommand(
            slug="sale-1", name="Sale", description="", price_kopecks=10000, old_price_kopecks=15000
        )
    )
    await CreateProduct(uow)(
        CreateProductCommand(slug="no-sale", name="NoSale", description="", price_kopecks=10000)
    )

    page = await ListProducts(uow)(ListProductsQuery(on_sale=True, limit=10))

    assert [p.slug for p in page.items] == ["sale-1"]


async def test_list_related_products_by_shared_tags(uow: FakeCatalogUnitOfWork) -> None:
    await _tag(uow, "pastelni", group="color")
    await _tag(uow, "dlia-divchynky")
    await CreateProduct(uow)(_cmd(slug="target", tags=("pastelni", "dlia-divchynky")))
    await CreateProduct(uow)(_cmd(slug="one-tag", tags=("pastelni",)))
    await CreateProduct(uow)(_cmd(slug="two-tags", tags=("pastelni", "dlia-divchynky")))
    await CreateProduct(uow)(_cmd(slug="unrelated"))

    related = await ListRelatedProducts(uow)("target")

    assert [p.slug for p in related] == ["two-tags", "one-tag"]


async def test_list_related_products_unknown_slug_is_empty(uow: FakeCatalogUnitOfWork) -> None:
    assert await ListRelatedProducts(uow)("nema") == []


async def test_facade_returns_prices_for_known_products_only(uow: FakeCatalogUnitOfWork) -> None:
    product = await CreateProduct(uow)(_cmd())
    unknown = uuid.uuid4()

    result = await CatalogFacade(uow).products_for_order([product.id, unknown, product.id])

    assert set(result) == {product.id}
    assert result[product.id].price_kopecks == 141000
    assert result[product.id].is_active


async def test_create_tag_requires_admin(uow: FakeCatalogUnitOfWork) -> None:
    guard = FakeAdminGuard()
    with pytest.raises(UnauthorizedError):
        await CreateTag(uow, auth=guard)(
            CreateTagCommand(group="recipient", slug="dlia-nei", name="Для неї", auth_token="bad")
        )
    assert guard.tokens == ["bad"]
    assert uow.committed_tags == {}
    assert uow.commits == 0


async def test_create_product_requires_admin(uow: FakeCatalogUnitOfWork) -> None:
    guard = FakeAdminGuard()
    with pytest.raises(UnauthorizedError):
        await CreateProduct(uow, auth=guard)(replace(_cmd(), auth_token=None))
    assert guard.tokens == [None]
    assert uow.committed_products == {}
    assert uow.commits == 0


async def test_create_product_with_admin_token(uow: FakeCatalogUnitOfWork) -> None:
    product = await CreateProduct(uow, auth=FakeAdminGuard())(replace(_cmd(), auth_token="good"))
    assert product.slug == "rozhevyi-shyk"

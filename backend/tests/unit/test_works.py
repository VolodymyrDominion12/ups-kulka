"""Unit tests for the works module (specs/021-our-works)."""

import uuid

import pytest

from tests.fakes.works import (
    FakeWorkAdminGuard,
    FakeWorkCatalogLookup,
    FakeWorkMediaLookup,
    FakeWorksUnitOfWork,
)
from ups_kulka.modules.works.application.dto import (
    CreateWorkCommand,
    ListAdminWorksQuery,
    ListPublicWorksQuery,
    ListWorksByProductQuery,
    UpdateWorkCommand,
    WorkIdCommand,
    WorkProductRefDTO,
)
from ups_kulka.modules.works.application.public import WorksFacade
from ups_kulka.modules.works.application.use_cases.list_works import (
    ListAdminWorks,
    ListPublicWorks,
    ListWorksByProduct,
)
from ups_kulka.modules.works.application.use_cases.manage_works import (
    CreateWork,
    DeleteWork,
    GetAdminWork,
    UpdateWork,
)
from ups_kulka.modules.works.domain.entities import Work, WorkImage, work_slug_base
from ups_kulka.modules.works.domain.errors import (
    InvalidWork,
    UnknownWorkMedia,
    UnknownWorkProducts,
    WorkNotFound,
)
from ups_kulka.shared.domain.errors import UnauthorizedError


def _make_image(pos: int = 0) -> WorkImage:
    mid = uuid.uuid4()
    return WorkImage(
        media_id=mid,
        position=pos,
        url_prefix=f"/media/{mid}",
        blur_data_url="data:image/webp;base64,AAA",
        width=800,
        height=1000,
    )


def _product_ref(*, slug: str = "rozhevyi-fontan", is_active: bool = True) -> WorkProductRefDTO:
    return WorkProductRefDTO(
        id=uuid.uuid4(),
        slug=slug,
        name="Рожевий фонтан",
        price_kopecks=125000,
        is_active=is_active,
    )


class TestWorkDomain:
    def test_slug_base_transliterates_ukrainian(self) -> None:
        assert work_slug_base("Фотозона на рочок Софійки!") == "fotozona-na-rochok-sofiiky"
        assert work_slug_base("🎈🎉") == "robota"
        assert work_slug_base("22") == "robota-22"

    def test_create_valid_work_dedupes_products_and_builds_variants(self) -> None:
        img = _make_image()
        pid = uuid.uuid4()
        work = Work.create(
            slug="fotozona-kyiv",
            title="  Фотозона Київ  ",
            description="  Ніжна арка  ",
            images=(img,),
            product_ids=(pid, pid),
        )
        assert work.title == "Фотозона Київ"
        assert work.description == "Ніжна арка"
        assert work.product_ids == (pid,)
        assert "640w" in work.images[0].variants

    def test_rejects_empty_title_or_missing_images(self) -> None:
        with pytest.raises(InvalidWork):
            Work.create(slug="test-work", title="   ", images=(_make_image(),))
        with pytest.raises(InvalidWork):
            Work.create(slug="test-work", title="Фотозона", images=())
        with pytest.raises(InvalidWork):
            Work.create(
                slug="test-work",
                title="Фотозона",
                images=tuple(_make_image(i) for i in range(11)),
            )
        with pytest.raises(InvalidWork):
            Work.create(
                slug="test-work",
                title="Фотозона",
                images=(_make_image(),),
                product_ids=tuple(uuid.uuid4() for _ in range(21)),
            )
        with pytest.raises(InvalidWork):
            Work.create(slug="!!", title="Фотозона", images=(_make_image(),))


class TestWorkUseCases:
    async def test_create_list_update_delete_and_facade(self) -> None:
        m1, m2 = uuid.uuid4(), uuid.uuid4()
        p_active = _product_ref(slug="fontan-1", is_active=True)
        p_hidden = _product_ref(slug="fontan-hidden", is_active=False)
        uow = FakeWorksUnitOfWork()
        media = FakeWorkMediaLookup(m1, m2)
        catalog = FakeWorkCatalogLookup([p_active, p_hidden])
        auth = FakeWorkAdminGuard()

        create = CreateWork(uow, media, catalog, auth)
        w1 = await create(
            CreateWorkCommand(
                title="Рожеве свято",
                description="Оформлення ресторану",
                media_ids=(m1,),
                product_ids=(p_active.id, p_hidden.id),
                auth_token="Bearer valid",
            )
        )
        assert w1.slug == "rozheve-sviato"
        assert len(w1.images) == 1
        assert len(w1.products) == 2

        # Duplicate title auto-deduplicates slug
        w2 = await create(
            CreateWorkCommand(
                title="Рожеве свято",
                is_active=False,
                media_ids=(m2,),
                product_ids=(p_active.id,),
                auth_token="Bearer valid",
            )
        )
        assert w2.slug == "rozheve-sviato-2"

        # Public listing returns only active works & active products
        public_list = await ListPublicWorks(uow, catalog)(ListPublicWorksQuery())
        assert public_list.total == 1
        assert public_list.items[0].id == w1.id
        assert [p.id for p in public_list.items[0].products] == [p_active.id]

        # By-product returns only active works linked to product slug
        by_prod = await ListWorksByProduct(uow, catalog)(
            ListWorksByProductQuery(product_slug="fontan-1")
        )
        assert [w.id for w in by_prod] == [w1.id]
        assert (
            await ListWorksByProduct(uow, catalog)(ListWorksByProductQuery(product_slug="missing"))
            == []
        )

        # Admin list supports search & filter
        admin_list = await ListAdminWorks(uow, catalog, auth)(
            ListAdminWorksQuery(is_active=False, auth_token="Bearer valid")
        )
        assert admin_list.total == 1
        assert admin_list.items[0].id == w2.id

        # Update work
        updated = await UpdateWork(uow, media, catalog, auth)(
            UpdateWorkCommand(
                work_id=w1.id,
                title="Оновлена фотозона",
                media_ids=(m2, m1),
                product_ids=(p_active.id,),
                auth_token="Bearer valid",
            )
        )
        assert updated.title == "Оновлена фотозона"
        assert [img.media_id for img in updated.images] == [m2, m1]

        # Get single work
        fetched = await GetAdminWork(uow, catalog, auth)(
            WorkIdCommand(work_id=w1.id, auth_token="Bearer valid")
        )
        assert fetched.title == "Оновлена фотозона"

        # Facade snapshot for social integrations
        facade = WorksFacade(uow, catalog)
        social = await facade.work_for_social(w1.id)
        assert social is not None
        assert social.title == "Оновлена фотозона"
        assert social.product_names == ("Рожевий фонтан",)
        assert await facade.work_for_social(uuid.uuid4()) is None

        # Filter public works by product slug (found + missing)
        pub_filtered = await ListPublicWorks(uow, catalog)(
            ListPublicWorksQuery(product_slug="fontan-1")
        )
        assert pub_filtered.total == 1
        pub_missing = await ListPublicWorks(uow, catalog)(
            ListPublicWorksQuery(product_slug="no-such-slug")
        )
        assert pub_missing.total == 0

        # Delete work & missing work errors
        await DeleteWork(uow, auth)(WorkIdCommand(work_id=w1.id, auth_token="Bearer valid"))
        with pytest.raises(WorkNotFound):
            await DeleteWork(uow, auth)(WorkIdCommand(work_id=w1.id, auth_token="Bearer valid"))
        with pytest.raises(WorkNotFound):
            await UpdateWork(uow, media, catalog, auth)(
                UpdateWorkCommand(work_id=w1.id, title="X", auth_token="Bearer valid")
            )
        with pytest.raises(WorkNotFound):
            await GetAdminWork(uow, catalog, auth)(
                WorkIdCommand(work_id=w1.id, auth_token="Bearer valid")
            )

    async def test_auth_and_validation_errors(self) -> None:
        m1 = uuid.uuid4()
        uow = FakeWorksUnitOfWork()
        media = FakeWorkMediaLookup(m1)
        catalog = FakeWorkCatalogLookup()
        auth = FakeWorkAdminGuard()
        create = CreateWork(uow, media, catalog, auth)

        with pytest.raises(UnauthorizedError):
            await create(CreateWorkCommand(title="Тест", media_ids=(m1,), auth_token=None))
        with pytest.raises(UnknownWorkMedia):
            await create(
                CreateWorkCommand(
                    title="Тест", media_ids=(uuid.uuid4(),), auth_token="Bearer valid"
                )
            )
        with pytest.raises(UnknownWorkProducts):
            await create(
                CreateWorkCommand(
                    title="Тест",
                    media_ids=(m1,),
                    product_ids=(uuid.uuid4(),),
                    auth_token="Bearer valid",
                )
            )

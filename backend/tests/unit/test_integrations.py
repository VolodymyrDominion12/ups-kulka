"""Unit tests for integrations domain, crypto and use cases (specs/022)."""

import uuid

import pytest

from tests.fakes.integrations import (
    FakeIntegrationsAdminGuard,
    FakeIntegrationsUnitOfWork,
    FakeSocialPublisher,
    FakeSocialSourceLookup,
)
from ups_kulka.modules.integrations.application.dto import (
    CreateIntegrationCommand,
    IntegrationIdCommand,
    ListIntegrationsQuery,
    ListSocialPublicationsQuery,
    PublishToSocialsCommand,
    RetrySocialPublicationCommand,
    SocialContentSnapshot,
    UpdateIntegrationCommand,
)
from ups_kulka.modules.integrations.application.use_cases.manage_integrations import (
    CreateIntegration,
    DeleteIntegration,
    GetIntegration,
    ListIntegrations,
    TestIntegration,
    UpdateIntegration,
)
from ups_kulka.modules.integrations.application.use_cases.publish_social import (
    ListSocialPublications,
    PublishToSocials,
    RetrySocialPublication,
)
from ups_kulka.modules.integrations.domain.caption import format_price_uah, render_caption
from ups_kulka.modules.integrations.domain.entities import (
    Integration,
    ProviderType,
    PublicationSourceType,
    PublicationStatus,
)
from ups_kulka.modules.integrations.domain.errors import (
    IntegrationNotFound,
    InvalidIntegration,
    InvalidPublicationRequest,
    PublicationSourceNotFound,
)
from ups_kulka.modules.integrations.infrastructure.crypto import HmacSecretCipher
from ups_kulka.shared.domain.errors import UnauthorizedError


class TestCryptoAndCaption:
    def test_encrypt_decrypt_and_tamper_detection(self) -> None:
        cipher = HmacSecretCipher("super-secret-master-key-for-tests-32+")
        token = "EAAGm0PX4ZCpsBA-example-meta-token-9876"
        c1 = cipher.encrypt(token)
        c2 = cipher.encrypt(token)
        assert c1 != c2  # fresh nonce each time
        assert c1.startswith("v1:")
        assert token not in c1
        assert cipher.decrypt(c1) == token
        assert cipher.mask(token) == "••••9876"
        assert cipher.mask("short") == "••••"

        # Tampering fails MAC check
        tampered = c1[:-2] + ("AA" if not c1.endswith("AA") else "BB")
        with pytest.raises(ValueError, match=r"authentication|Corrupted"):
            cipher.decrypt(tampered)

        # Wrong master key fails MAC check
        other = HmacSecretCipher("different-master-key-for-tests-32+")
        with pytest.raises(ValueError, match="authentication"):
            other.decrypt(c1)

    def test_render_caption_templates(self) -> None:
        assert format_price_uah(125_000) == "1250 грн"
        assert format_price_uah(125_050) == "1250 грн 50 коп"
        text = render_caption(
            "",
            is_product=True,
            name="Рожевий фонтан",
            description="Ніжні кульки",
            url="https://ups-kulka.ua/tovar/rozhevyi",
            price_kopecks=125_000,
        )
        assert "Рожевий фонтан" in text
        assert "1250 грн" in text
        assert "https://ups-kulka.ua/tovar/rozhevyi" in text

        custom = render_caption(
            "{name} -> {url}",
            is_product=False,
            name="Фотозона",
            description="",
            url="https://ups-kulka.ua/nashi-roboty#fotozona",
        )
        assert custom == "Фотозона -> https://ups-kulka.ua/nashi-roboty#fotozona"


class TestIntegrationDomain:
    def test_provider_validation(self) -> None:
        ig = Integration.create(
            name="Instagram Основний",
            provider="instagram",
            config={"account_id": "17841400001"},
        )
        assert ig.provider == ProviderType.INSTAGRAM

        tt = Integration.create(
            name="TikTok Салон",
            provider="tiktok",
            config={"account_id": "ups_kulka"},
        )
        assert tt.config["privacy_level"] == "PUBLIC_TO_EVERYONE"
        assert tt.config["post_mode"] == "DIRECT_POST"

        wh = Integration.create(
            name="Make.com",
            provider="webhook",
            config={"endpoint_url": "https://hook.eu1.make.com/abc"},
        )
        assert wh.config["http_method"] == "POST"

        with pytest.raises(InvalidIntegration):
            Integration.create(name="X", provider="unknown", config={})
        with pytest.raises(InvalidIntegration):
            Integration.create(name="IG", provider="instagram", config={})
        with pytest.raises(InvalidIntegration):
            Integration.create(name="WH", provider="webhook", config={"endpoint_url": "ftp://bad"})
        with pytest.raises(InvalidIntegration):
            Integration.create(name="   ", provider="webhook", config={"endpoint_url": "https://a"})
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="x" * 121, provider="webhook", config={"endpoint_url": "https://a"}
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="WH",
                provider="webhook",
                config={"endpoint_url": "https://a", "http_method": "DELETE"},
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="TT",
                provider="tiktok",
                config={"account_id": "1", "privacy_level": "BAD"},
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="TT",
                provider="tiktok",
                config={"account_id": "1", "post_mode": "BAD"},
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="WH",
                provider="webhook",
                caption_template="x" * 2001,
                config={"endpoint_url": "https://a"},
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="WH",
                provider="webhook",
                config={f"k{i}": "v" for i in range(21)},
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="WH",
                provider="webhook",
                config={"": "v"},
            )
        with pytest.raises(InvalidIntegration):
            Integration.create(
                name="WH",
                provider="webhook",
                config={"endpoint_url": "https://" + "a" * 500},
            )

        ig.update(
            is_enabled=False,
            auto_select=True,
            dry_run=True,
            caption_template="{name}",
            config={"account_id": "17841400002"},
            has_secret=False,
            secret_hint="",
        )
        assert ig.is_enabled is False
        assert ig.dry_run is True
        assert ig.caption_template == "{name}"


class TestIntegrationsUseCases:
    async def test_crud_test_publish_and_retry(self) -> None:
        uow = FakeIntegrationsUnitOfWork()
        cipher = HmacSecretCipher("test-master-key-at-least-32-chars!!")
        publisher = FakeSocialPublisher()
        auth = FakeIntegrationsAdminGuard()

        product_id = uuid.uuid4()
        work_id = uuid.uuid4()
        sources = FakeSocialSourceLookup(
            [
                SocialContentSnapshot(
                    source_type=PublicationSourceType.PRODUCT,
                    source_id=product_id,
                    title="Бокс-сюрприз",
                    description="Рожевий бокс",
                    public_url="https://ups-kulka.ua/tovar/boks",
                    image_urls=("https://ups-kulka.ua/media/1/1280w.webp",),
                    price_kopecks=150_000,
                ),
                SocialContentSnapshot(
                    source_type=PublicationSourceType.WORK,
                    source_id=work_id,
                    title="Фотозона Київ",
                    description="Живе фото",
                    public_url="https://ups-kulka.ua/nashi-roboty#fotozona",
                    image_urls=("https://ups-kulka.ua/media/2/1280w.webp",),
                ),
            ]
        )

        create = CreateIntegration(uow, cipher, auth)
        ig = await create(
            CreateIntegrationCommand(
                name="Instagram УПС",
                provider="instagram",
                config={"account_id": "17841400"},
                secret="ig-super-secret-token-1234",
                auto_select=True,
                auth_token="Bearer valid",
            )
        )
        assert ig.has_secret is True
        assert ig.secret_hint == "••••1234"

        tt = await create(
            CreateIntegrationCommand(
                name="TikTok УПС",
                provider="tiktok",
                config={"account_id": "ups_kulka"},
                secret="tt-token-5678",
                auth_token="Bearer valid",
            )
        )

        # Updating without secret preserves existing encrypted secret
        updated_ig = await UpdateIntegration(uow, cipher, auth)(
            UpdateIntegrationCommand(
                integration_id=ig.id,
                name="Instagram УПС Київ",
                auth_token="Bearer valid",
            )
        )
        assert updated_ig.name == "Instagram УПС Київ"
        assert updated_ig.has_secret is True
        assert updated_ig.secret_hint == "••••1234"

        # Update with new secret and clear_secret
        rotated = await UpdateIntegration(uow, cipher, auth)(
            UpdateIntegrationCommand(
                integration_id=ig.id,
                secret="brand-new-secret-9999",
                auth_token="Bearer valid",
            )
        )
        assert rotated.secret_hint == "••••9999"
        cleared = await UpdateIntegration(uow, cipher, auth)(
            UpdateIntegrationCommand(
                integration_id=ig.id,
                clear_secret=True,
                auth_token="Bearer valid",
            )
        )
        assert cleared.has_secret is False
        # Restore secret for subsequent publish tests
        await UpdateIntegration(uow, cipher, auth)(
            UpdateIntegrationCommand(
                integration_id=ig.id,
                secret="ig-super-secret-token-1234",
                auth_token="Bearer valid",
            )
        )

        # Test connection saves last_test_ok
        test_res = await TestIntegration(uow, cipher, publisher, auth)(
            IntegrationIdCommand(integration_id=ig.id, auth_token="Bearer valid")
        )
        assert test_res.ok is True
        fetched = await GetIntegration(uow, auth)(
            IntegrationIdCommand(integration_id=ig.id, auth_token="Bearer valid")
        )
        assert fetched.last_test_ok is True

        # Cross-post product to IG (succeeds) and TikTok (fails)
        publisher.fail_providers.add(ProviderType.TIKTOK)
        batch = await PublishToSocials(uow, sources, cipher, publisher, auth)(
            PublishToSocialsCommand(
                source_type="product",
                source_id=product_id,
                integration_ids=(ig.id, tt.id),
                auth_token="Bearer valid",
            )
        )
        assert len(batch.results) == 2
        assert batch.results[0].status == PublicationStatus.PUBLISHED.value
        assert batch.results[1].status == PublicationStatus.FAILED.value

        # Retry failed TikTok publication after fixing error
        publisher.fail_providers.clear()
        retried = await RetrySocialPublication(uow, sources, cipher, publisher, auth)(
            RetrySocialPublicationCommand(
                publication_id=batch.results[1].id, auth_token="Bearer valid"
            )
        )
        assert retried.status == PublicationStatus.PUBLISHED.value

        # Publish work as well & list history
        work_batch = await PublishToSocials(uow, sources, cipher, publisher, auth)(
            PublishToSocialsCommand(
                source_type="work",
                source_id=work_id,
                integration_ids=(ig.id,),
                caption_override="Власний підпис для фотозони",
                auth_token="Bearer valid",
            )
        )
        assert work_batch.results[0].caption == "Власний підпис для фотозони"

        history = await ListSocialPublications(uow, auth)(
            ListSocialPublicationsQuery(auth_token="Bearer valid")
        )
        assert history.total == 3

        listed = await ListIntegrations(uow, auth)(ListIntegrationsQuery(auth_token="Bearer valid"))
        assert len(listed) == 2

        await DeleteIntegration(uow, auth)(
            IntegrationIdCommand(integration_id=tt.id, auth_token="Bearer valid")
        )
        with pytest.raises(IntegrationNotFound):
            await GetIntegration(uow, auth)(
                IntegrationIdCommand(integration_id=tt.id, auth_token="Bearer valid")
            )

    async def test_auth_and_error_guards(self) -> None:
        uow = FakeIntegrationsUnitOfWork()
        cipher = HmacSecretCipher("test-master-key-at-least-32-chars!!")
        publisher = FakeSocialPublisher()
        auth = FakeIntegrationsAdminGuard()
        sources = FakeSocialSourceLookup()

        with pytest.raises(UnauthorizedError):
            await ListIntegrations(uow, auth)(ListIntegrationsQuery(auth_token=None))

        pub_uc = PublishToSocials(uow, sources, cipher, publisher, auth)
        with pytest.raises(InvalidPublicationRequest):
            await pub_uc(
                PublishToSocialsCommand(
                    source_type="product",
                    source_id=uuid.uuid4(),
                    integration_ids=(),
                    auth_token="Bearer valid",
                )
            )
        with pytest.raises(PublicationSourceNotFound):
            await pub_uc(
                PublishToSocialsCommand(
                    source_type="product",
                    source_id=uuid.uuid4(),
                    integration_ids=(uuid.uuid4(),),
                    auth_token="Bearer valid",
                )
            )
        with pytest.raises(InvalidPublicationRequest):
            await pub_uc(
                PublishToSocialsCommand(
                    source_type="invalid",
                    source_id=uuid.uuid4(),
                    integration_ids=(uuid.uuid4(),),
                    auth_token="Bearer valid",
                )
            )
        with pytest.raises(InvalidPublicationRequest):
            await ListSocialPublications(uow, auth)(
                ListSocialPublicationsQuery(status="bad_status", auth_token="Bearer valid")
            )
        with pytest.raises(IntegrationNotFound):
            await UpdateIntegration(uow, cipher, auth)(
                UpdateIntegrationCommand(integration_id=uuid.uuid4(), auth_token="Bearer valid")
            )
        with pytest.raises(IntegrationNotFound):
            await DeleteIntegration(uow, auth)(
                IntegrationIdCommand(integration_id=uuid.uuid4(), auth_token="Bearer valid")
            )
        with pytest.raises(IntegrationNotFound):
            await TestIntegration(uow, cipher, publisher, auth)(
                IntegrationIdCommand(integration_id=uuid.uuid4(), auth_token="Bearer valid")
            )

        # Disabled integration fails cleanly in batch & blocks retry
        disabled = await CreateIntegration(uow, cipher, auth)(
            CreateIntegrationCommand(
                name="Disabled FB",
                provider="facebook",
                is_enabled=False,
                config={"account_id": "fb-1"},
                auth_token="Bearer valid",
            )
        )
        pid = uuid.uuid4()
        sources.store[(PublicationSourceType.PRODUCT, pid)] = SocialContentSnapshot(
            source_type=PublicationSourceType.PRODUCT,
            source_id=pid,
            title="Товар",
            description="",
            public_url="https://site/tovar/t",
        )
        res = await pub_uc(
            PublishToSocialsCommand(
                source_type="product",
                source_id=pid,
                integration_ids=(disabled.id,),
                auth_token="Bearer valid",
            )
        )
        assert res.results[0].status == PublicationStatus.FAILED.value
        with pytest.raises(InvalidPublicationRequest):
            await RetrySocialPublication(uow, sources, cipher, publisher, auth)(
                RetrySocialPublicationCommand(
                    publication_id=res.results[0].id, auth_token="Bearer valid"
                )
            )

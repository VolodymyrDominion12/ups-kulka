"""Unit tests for HttpSocialPublisher adapters using httpx.MockTransport (no network)."""

import json
import uuid

import httpx

from ups_kulka.modules.integrations.application.dto import PublishRequest
from ups_kulka.modules.integrations.domain.entities import (
    ProviderType,
    PublicationSourceType,
    PublicationStatus,
)
from ups_kulka.modules.integrations.infrastructure.publishers import HttpSocialPublisher


def _req(
    provider: ProviderType,
    *,
    config: dict[str, str],
    secret: str | None = None,
    dry_run: bool = False,
    images: tuple[str, ...] = ("https://ups-kulka.ua/media/1/1280w.webp",),
) -> PublishRequest:
    return PublishRequest(
        integration_name=f"Test {provider.value}",
        provider=provider,
        dry_run=dry_run,
        config=config,
        secret="test-access-token" if secret is None else secret,
        source_type=PublicationSourceType.PRODUCT,
        source_id=uuid.uuid4(),
        title="Фонтан з кульок",
        caption="Опис композиції",
        public_url="https://ups-kulka.ua/tovar/fontan",
        image_urls=images,
        price_kopecks=125_000,
    )


async def test_dry_run_skips_http() -> None:
    def _fail(_: httpx.Request) -> httpx.Response:
        raise AssertionError("No HTTP call should happen in dry_run")

    pub = HttpSocialPublisher(transport=httpx.MockTransport(_fail))
    test_res = await pub.test_connection(
        provider=ProviderType.INSTAGRAM,
        dry_run=True,
        config={"account_id": "123"},
        secret=None,
    )
    assert test_res.ok is True

    res = await pub.publish(_req(ProviderType.TIKTOK, config={"account_id": "1"}, dry_run=True))
    assert res.status == PublicationStatus.DRY_RUN
    assert res.external_id.startswith("dry-run-")


async def test_instagram_single_and_carousel() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url.path))
        if request.url.path.endswith("/media"):
            return httpx.Response(200, json={"id": f"container-{len(seen)}"})
        if request.url.path.endswith("/media_publish"):
            return httpx.Response(200, json={"id": "ig-post-42"})
        return httpx.Response(200, json={"id": "1784", "username": "ups_kulka"})

    pub = HttpSocialPublisher(transport=httpx.MockTransport(handler))
    test_res = await pub.test_connection(
        provider=ProviderType.INSTAGRAM,
        dry_run=False,
        config={"account_id": "1784"},
        secret="tok",
    )
    assert test_res.ok is True
    assert "ups_kulka" in test_res.message

    res = await pub.publish(
        _req(
            ProviderType.INSTAGRAM,
            config={"account_id": "1784"},
            images=("https://site/1.webp", "https://site/2.webp"),
        )
    )
    assert res.status == PublicationStatus.PUBLISHED
    assert res.external_id == "ig-post-42"


async def test_facebook_tiktok_telegram_and_webhook() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "graph.facebook.com" in url:
            return httpx.Response(200, json={"post_id": "fb_999"})
        if "open.tiktokapis.com" in url:
            body = json.loads(request.content)
            assert body["media_type"] == "PHOTO"
            return httpx.Response(
                200, json={"data": {"publish_id": "tt_777"}, "error": {"code": "ok"}}
            )
        if "api.telegram.org" in url:
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 55}})
        if "hooks.example.com" in url:
            assert request.headers.get("X-Api-Key") == "my-key"
            return httpx.Response(200, json={"id": "wh-1", "url": "https://hooks.example.com/1"})
        return httpx.Response(500, text="unexpected")

    pub = HttpSocialPublisher(transport=httpx.MockTransport(handler))

    fb = await pub.publish(_req(ProviderType.FACEBOOK, config={"account_id": "page1"}))
    assert fb.status == PublicationStatus.PUBLISHED
    assert fb.external_id == "fb_999"

    tt = await pub.publish(_req(ProviderType.TIKTOK, config={"account_id": "creator1"}))
    assert tt.status == PublicationStatus.PUBLISHED
    assert tt.external_id == "tt_777"

    tg = await pub.publish(_req(ProviderType.TELEGRAM, config={"account_id": "@ups_kulka"}))
    assert tg.status == PublicationStatus.PUBLISHED
    assert tg.external_url == "https://t.me/ups_kulka/55"

    wh = await pub.publish(
        _req(
            ProviderType.WEBHOOK,
            config={
                "endpoint_url": "https://hooks.example.com/publish",
                "auth_header_name": "X-Api-Key",
            },
            secret="my-key",
        )
    )
    assert wh.status == PublicationStatus.PUBLISHED
    assert wh.external_id == "wh-1"


async def test_provider_http_error_returns_failed_result() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": {"message": "Invalid OAuth token"}})

    pub = HttpSocialPublisher(transport=httpx.MockTransport(handler))
    res = await pub.publish(_req(ProviderType.FACEBOOK, config={"account_id": "page1"}))
    assert res.status == PublicationStatus.FAILED
    assert "Invalid OAuth token" in res.error_message

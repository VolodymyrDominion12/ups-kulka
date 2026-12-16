"""HTTP adapters for Instagram, Facebook, TikTok Photo Post, Telegram and Webhook."""

import json
import uuid
from datetime import UTC, datetime
from typing import Any

import httpx

from ups_kulka.modules.integrations.application.dto import (
    PublishRequest,
    PublishResult,
    TestConnectionResult,
)
from ups_kulka.modules.integrations.domain.entities import ProviderType, PublicationStatus

_DEFAULT_TIMEOUT = 20.0
_META_GRAPH_BASE = "https://graph.facebook.com"
_TIKTOK_API_BASE = "https://open.tiktokapis.com"
_TELEGRAM_API_BASE = "https://api.telegram.org"


def _extract_error(response: httpx.Response) -> str:
    try:
        data = response.json()
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict) and err.get("message"):
                return f"HTTP {response.status_code}: {err['message']}"
            if isinstance(data.get("description"), str):
                return f"HTTP {response.status_code}: {data['description']}"
            if isinstance(err, str):
                return f"HTTP {response.status_code}: {err}"
    except ValueError:
        pass
    snippet = response.text.strip()[:240]
    return f"HTTP {response.status_code}: {snippet or 'Невідома помилка зовнішнього сервісу'}"


class HttpSocialPublisher:
    """Real HTTP social publisher with dry-run support and safe error isolation."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=_DEFAULT_TIMEOUT, transport=self._transport)

    async def test_connection(
        self,
        *,
        provider: ProviderType,
        dry_run: bool,
        config: dict[str, str],
        secret: str | None,
    ) -> TestConnectionResult:
        if dry_run:
            return TestConnectionResult(
                ok=True,
                message=(
                    "Тестовий режим (dry-run): конфігурація валідна, зовнішній запит не надсилався"
                ),
            )
        if provider != ProviderType.WEBHOOK and not secret:
            return TestConnectionResult(
                ok=False,
                message="Не задано токен доступу (секрет) для цієї інтеграції",
            )
        try:
            async with self._client() as client:
                if provider == ProviderType.INSTAGRAM:
                    return await self._test_meta(client, config, secret or "", fields="id,username")
                if provider == ProviderType.FACEBOOK:
                    return await self._test_meta(client, config, secret or "", fields="id,name")
                if provider == ProviderType.TIKTOK:
                    return await self._test_tiktok(client, secret or "")
                if provider == ProviderType.TELEGRAM:
                    return await self._test_telegram(client, config, secret or "")
                return await self._test_webhook(client, config, secret)
        except httpx.HTTPError as exc:
            return TestConnectionResult(ok=False, message=f"Помилка з'єднання: {exc}")

    async def publish(self, request: PublishRequest) -> PublishResult:
        if request.dry_run:
            return PublishResult(
                status=PublicationStatus.DRY_RUN,
                external_id=f"dry-run-{uuid.uuid4().hex[:10]}",
                external_url="",
                error_message="",
            )
        if request.provider != ProviderType.WEBHOOK and not request.secret:
            return PublishResult(
                status=PublicationStatus.FAILED,
                error_message="Не задано токен доступу (секрет) для цієї інтеграції",
            )
        try:
            async with self._client() as client:
                if request.provider == ProviderType.INSTAGRAM:
                    return await self._publish_instagram(client, request)
                if request.provider == ProviderType.FACEBOOK:
                    return await self._publish_facebook(client, request)
                if request.provider == ProviderType.TIKTOK:
                    return await self._publish_tiktok(client, request)
                if request.provider == ProviderType.TELEGRAM:
                    return await self._publish_telegram(client, request)
                return await self._publish_webhook(client, request)
        except httpx.HTTPError as exc:
            return PublishResult(
                status=PublicationStatus.FAILED,
                error_message=f"Помилка мережі при публікації: {exc}",
            )

    async def _test_meta(
        self,
        client: httpx.AsyncClient,
        config: dict[str, str],
        token: str,
        *,
        fields: str,
    ) -> TestConnectionResult:
        version = config.get("graph_api_version", "v21.0")
        account_id = config["account_id"]
        resp = await client.get(
            f"{_META_GRAPH_BASE}/{version}/{account_id}",
            params={"fields": fields, "access_token": token},
        )
        if resp.is_success:
            data = resp.json()
            label = data.get("username") or data.get("name") or account_id
            return TestConnectionResult(ok=True, message=f"Підключено успішно: {label}")
        return TestConnectionResult(ok=False, message=_extract_error(resp))

    async def _test_tiktok(self, client: httpx.AsyncClient, token: str) -> TestConnectionResult:
        resp = await client.post(
            f"{_TIKTOK_API_BASE}/v2/post/publish/creator_info/query/",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={},
        )
        if resp.is_success:
            data = resp.json()
            err = data.get("error", {})
            if err and err.get("code") not in (None, "", "ok"):
                return TestConnectionResult(
                    ok=False,
                    message=f"TikTok API: {err.get('message') or err.get('code')}",
                )
            nick = data.get("data", {}).get("creator_nickname") or "TikTok"
            return TestConnectionResult(ok=True, message=f"Підключено до TikTok: {nick}")
        return TestConnectionResult(ok=False, message=_extract_error(resp))

    async def _test_telegram(
        self,
        client: httpx.AsyncClient,
        config: dict[str, str],
        token: str,
    ) -> TestConnectionResult:
        chat_id = config["account_id"]
        resp = await client.get(
            f"{_TELEGRAM_API_BASE}/bot{token}/getChat",
            params={"chat_id": chat_id},
        )
        if resp.is_success and resp.json().get("ok"):
            chat = resp.json().get("result", {})
            title = chat.get("title") or chat.get("username") or chat_id
            return TestConnectionResult(ok=True, message=f"Підключено до Telegram: {title}")
        return TestConnectionResult(ok=False, message=_extract_error(resp))

    async def _test_webhook(
        self,
        client: httpx.AsyncClient,
        config: dict[str, str],
        secret: str | None,
    ) -> TestConnectionResult:
        url = config["endpoint_url"]
        method = config.get("http_method", "POST").upper()
        headers = self._webhook_headers(config, secret)
        payload = {
            "event": "integration.test",
            "checked_at": datetime.now(UTC).isoformat(),
        }
        resp = await client.request(method, url, json=payload, headers=headers)
        if resp.is_success:
            return TestConnectionResult(
                ok=True,
                message=f"Webhook відповів HTTP {resp.status_code}",
            )
        return TestConnectionResult(ok=False, message=_extract_error(resp))

    async def _publish_instagram(
        self, client: httpx.AsyncClient, request: PublishRequest
    ) -> PublishResult:
        if not request.image_urls:
            return PublishResult(
                status=PublicationStatus.FAILED,
                error_message="Для публікації в Instagram потрібне хоча б одне фото",
            )
        version = request.config.get("graph_api_version", "v21.0")
        account_id = request.config["account_id"]
        token = request.secret or ""
        base = f"{_META_GRAPH_BASE}/{version}/{account_id}"

        if len(request.image_urls) == 1:
            create_resp = await client.post(
                f"{base}/media",
                data={
                    "image_url": request.image_urls[0],
                    "caption": request.caption,
                    "access_token": token,
                },
            )
            if not create_resp.is_success:
                return PublishResult(
                    status=PublicationStatus.FAILED, error_message=_extract_error(create_resp)
                )
            creation_id = str(create_resp.json().get("id", ""))
        else:
            children: list[str] = []
            for img_url in request.image_urls[:10]:
                item_resp = await client.post(
                    f"{base}/media",
                    data={
                        "image_url": img_url,
                        "is_carousel_item": "true",
                        "access_token": token,
                    },
                )
                if not item_resp.is_success:
                    return PublishResult(
                        status=PublicationStatus.FAILED, error_message=_extract_error(item_resp)
                    )
                children.append(str(item_resp.json().get("id", "")))
            carousel_resp = await client.post(
                f"{base}/media",
                data={
                    "media_type": "CAROUSEL",
                    "children": ",".join(children),
                    "caption": request.caption,
                    "access_token": token,
                },
            )
            if not carousel_resp.is_success:
                return PublishResult(
                    status=PublicationStatus.FAILED, error_message=_extract_error(carousel_resp)
                )
            creation_id = str(carousel_resp.json().get("id", ""))

        publish_resp = await client.post(
            f"{base}/media_publish",
            data={"creation_id": creation_id, "access_token": token},
        )
        if not publish_resp.is_success:
            return PublishResult(
                status=PublicationStatus.FAILED, error_message=_extract_error(publish_resp)
            )
        post_id = str(publish_resp.json().get("id", ""))
        return PublishResult(status=PublicationStatus.PUBLISHED, external_id=post_id)

    async def _publish_facebook(
        self, client: httpx.AsyncClient, request: PublishRequest
    ) -> PublishResult:
        version = request.config.get("graph_api_version", "v21.0")
        page_id = request.config["account_id"]
        token = request.secret or ""
        base = f"{_META_GRAPH_BASE}/{version}/{page_id}"

        if not request.image_urls:
            resp = await client.post(
                f"{base}/feed",
                data={
                    "message": request.caption,
                    "link": request.public_url,
                    "access_token": token,
                },
            )
        elif len(request.image_urls) == 1:
            resp = await client.post(
                f"{base}/photos",
                data={
                    "url": request.image_urls[0],
                    "caption": request.caption,
                    "access_token": token,
                },
            )
        else:
            media_fbids: list[dict[str, str]] = []
            for img_url in request.image_urls[:10]:
                photo_resp = await client.post(
                    f"{base}/photos",
                    data={"url": img_url, "published": "false", "access_token": token},
                )
                if not photo_resp.is_success:
                    return PublishResult(
                        status=PublicationStatus.FAILED, error_message=_extract_error(photo_resp)
                    )
                media_fbids.append({"media_fbid": str(photo_resp.json().get("id", ""))})
            form: dict[str, Any] = {"message": request.caption, "access_token": token}
            for idx, item in enumerate(media_fbids):
                form[f"attached_media[{idx}]"] = json.dumps(item)
            resp = await client.post(f"{base}/feed", data=form)

        if not resp.is_success:
            return PublishResult(
                status=PublicationStatus.FAILED, error_message=_extract_error(resp)
            )
        data = resp.json()
        post_id = str(data.get("post_id") or data.get("id") or "")
        ext_url = f"https://www.facebook.com/{post_id}" if post_id else ""
        return PublishResult(
            status=PublicationStatus.PUBLISHED, external_id=post_id, external_url=ext_url
        )

    async def _publish_tiktok(
        self, client: httpx.AsyncClient, request: PublishRequest
    ) -> PublishResult:
        if not request.image_urls:
            return PublishResult(
                status=PublicationStatus.FAILED,
                error_message="Для фото-публікації в TikTok потрібне хоча б одне фото",
            )
        token = request.secret or ""
        privacy = request.config.get("privacy_level", "PUBLIC_TO_EVERYONE")
        post_mode = request.config.get("post_mode", "DIRECT_POST")
        payload = {
            "post_info": {
                "title": request.title[:90],
                "description": request.caption[:4000],
                "privacy_level": privacy,
                "disable_comment": False,
                "auto_add_music": True,
            },
            "source_info": {
                "source": "PULL_FROM_URL",
                "photo_cover_index": 0,
                "photo_images": list(request.image_urls[:35]),
            },
            "post_mode": post_mode,
            "media_type": "PHOTO",
        }
        resp = await client.post(
            f"{_TIKTOK_API_BASE}/v2/post/publish/content/init/",
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=UTF-8",
            },
            json=payload,
        )
        if not resp.is_success:
            return PublishResult(
                status=PublicationStatus.FAILED, error_message=_extract_error(resp)
            )
        data = resp.json()
        err = data.get("error", {})
        if err and err.get("code") not in (None, "", "ok"):
            return PublishResult(
                status=PublicationStatus.FAILED,
                error_message=f"TikTok API: {err.get('message') or err.get('code')}",
            )
        publish_id = str(data.get("data", {}).get("publish_id", ""))
        return PublishResult(status=PublicationStatus.PUBLISHED, external_id=publish_id)

    async def _publish_telegram(
        self, client: httpx.AsyncClient, request: PublishRequest
    ) -> PublishResult:
        token = request.secret or ""
        chat_id = request.config["account_id"]
        base = f"{_TELEGRAM_API_BASE}/bot{token}"

        if not request.image_urls:
            resp = await client.post(
                f"{base}/sendMessage",
                json={"chat_id": chat_id, "text": request.caption[:4096]},
            )
        elif len(request.image_urls) == 1:
            resp = await client.post(
                f"{base}/sendPhoto",
                json={
                    "chat_id": chat_id,
                    "photo": request.image_urls[0],
                    "caption": request.caption[:1024],
                },
            )
        else:
            media = [
                {
                    "type": "photo",
                    "media": url,
                    **({"caption": request.caption[:1024]} if idx == 0 else {}),
                }
                for idx, url in enumerate(request.image_urls[:10])
            ]
            resp = await client.post(
                f"{base}/sendMediaGroup",
                json={"chat_id": chat_id, "media": media},
            )

        if not resp.is_success or not resp.json().get("ok"):
            return PublishResult(
                status=PublicationStatus.FAILED, error_message=_extract_error(resp)
            )
        result = resp.json().get("result")
        first = result[0] if isinstance(result, list) and result else result
        msg_id = str(first.get("message_id", "")) if isinstance(first, dict) else ""
        ext_url = ""
        if chat_id.startswith("@") and msg_id:
            ext_url = f"https://t.me/{chat_id.lstrip('@')}/{msg_id}"
        return PublishResult(
            status=PublicationStatus.PUBLISHED, external_id=msg_id, external_url=ext_url
        )

    async def _publish_webhook(
        self, client: httpx.AsyncClient, request: PublishRequest
    ) -> PublishResult:
        url = request.config["endpoint_url"]
        method = request.config.get("http_method", "POST").upper()
        headers = self._webhook_headers(request.config, request.secret)
        payload = {
            "event": "social.publish",
            "integration_name": request.integration_name,
            "source_type": request.source_type.value,
            "source_id": str(request.source_id),
            "title": request.title,
            "caption": request.caption,
            "price_kopecks": request.price_kopecks,
            "url": request.public_url,
            "images": list(request.image_urls),
            "published_at": datetime.now(UTC).isoformat(),
        }
        resp = await client.request(method, url, json=payload, headers=headers)
        if not resp.is_success:
            return PublishResult(
                status=PublicationStatus.FAILED, error_message=_extract_error(resp)
            )
        ext_id = ""
        ext_url = ""
        try:
            body = resp.json()
            if isinstance(body, dict):
                ext_id = str(body.get("id") or body.get("external_id") or "")
                ext_url = str(body.get("url") or body.get("external_url") or "")
        except ValueError:
            pass
        return PublishResult(
            status=PublicationStatus.PUBLISHED,
            external_id=ext_id or f"webhook-{resp.status_code}",
            external_url=ext_url,
        )

    @staticmethod
    def _webhook_headers(config: dict[str, str], secret: str | None) -> dict[str, str]:
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if secret:
            header_name = config.get("auth_header_name", "Authorization").strip() or "Authorization"
            headers[header_name] = secret
        for key, value in config.items():
            if key.startswith("header:") and len(key) > len("header:"):
                headers[key.removeprefix("header:").strip()] = value
        return headers

"""Integrations and social publishing API tests on real PostgreSQL (specs/022)."""

import io
import uuid

import pytest
from httpx import AsyncClient
from PIL import Image

from tests.conftest import QueryCounter

pytestmark = pytest.mark.integration

INTEGRATIONS_API = "/api/v1/admin/integrations"
PUBLICATIONS_API = "/api/v1/admin/social-publications"


async def _headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post("/api/v1/admin/auth/login", json={"password": "admin123"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (400, 500), color=(220, 190, 240)).save(buf, format="JPEG")
    return buf.getvalue()


async def test_integrations_require_auth(client: AsyncClient) -> None:
    iid = uuid.uuid4()
    calls = [
        client.get(INTEGRATIONS_API),
        client.post(INTEGRATIONS_API, json={"name": "IG", "provider": "instagram", "config": {}}),
        client.get(f"{INTEGRATIONS_API}/{iid}"),
        client.patch(f"{INTEGRATIONS_API}/{iid}", json={"name": "IG"}),
        client.delete(f"{INTEGRATIONS_API}/{iid}"),
        client.post(f"{INTEGRATIONS_API}/{iid}/test"),
        client.get(PUBLICATIONS_API),
        client.post(
            PUBLICATIONS_API,
            json={
                "source_type": "product",
                "source_id": str(iid),
                "integration_ids": [str(iid)],
            },
        ),
        client.post(f"{PUBLICATIONS_API}/{iid}/retry"),
    ]
    for call in calls:
        resp = await call
        assert resp.status_code == 401
        assert resp.json()["code"] == "unauthorized"


async def test_integrations_lifecycle_secrets_masked_and_dry_run_publish(
    client: AsyncClient, query_counter: QueryCounter
) -> None:
    headers = await _headers(client)

    # Validation error for unknown provider / missing config
    bad = await client.post(
        INTEGRATIONS_API,
        json={"name": "Bad", "provider": "instagram", "config": {}},
        headers=headers,
    )
    assert bad.status_code == 422
    assert bad.json()["code"] == "invalid_integration"

    raw_secret = "very-secret-instagram-token-9876"
    created = await client.post(
        INTEGRATIONS_API,
        json={
            "name": "Instagram Основний",
            "provider": "instagram",
            "is_enabled": True,
            "auto_select": True,
            "dry_run": True,
            "config": {"account_id": "17841400001"},
            "secret": raw_secret,
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    ig = created.json()
    assert ig["has_secret"] is True
    assert ig["secret_hint"] == "••••9876"
    assert raw_secret not in created.text

    # Patch without secret preserves secret
    patched = await client.patch(
        f"{INTEGRATIONS_API}/{ig['id']}",
        json={"name": "Instagram Київ"},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["has_secret"] is True
    assert patched.json()["secret_hint"] == "••••9876"

    # Test dry-run connection
    tested = await client.post(f"{INTEGRATIONS_API}/{ig['id']}/test", headers=headers)
    assert tested.status_code == 200
    assert tested.json()["ok"] is True

    # Create a product & a work and publish both in dry-run mode
    media_resp = await client.post(
        "/api/v1/admin/media",
        files={"file": ("photo.jpg", _jpeg_bytes(), "image/jpeg")},
        headers=headers,
    )
    assert media_resp.status_code == 201
    media_id = media_resp.json()["id"]

    prod_resp = await client.post(
        "/api/v1/admin/catalog/products",
        json={"name": "Букет кульок", "price_kopecks": 95_000, "media_ids": [media_id]},
        headers=headers,
    )
    assert prod_resp.status_code == 201
    prod_id = prod_resp.json()["id"]

    work_resp = await client.post(
        "/api/v1/admin/works",
        json={"title": "Робота для соцмереж", "media_ids": [media_id], "product_ids": [prod_id]},
        headers=headers,
    )
    assert work_resp.status_code == 201
    work_id = work_resp.json()["id"]

    for src_type, src_id in (("product", prod_id), ("work", work_id)):
        pub = await client.post(
            PUBLICATIONS_API,
            json={
                "source_type": src_type,
                "source_id": src_id,
                "integration_ids": [ig["id"]],
            },
            headers=headers,
        )
        assert pub.status_code == 200, pub.text
        assert pub.json()["results"][0]["status"] == "dry_run"

    # Query count stays constant on listing integrations and publications
    query_counter.reset()
    with query_counter.assert_max_queries(3):
        list_int = await client.get(INTEGRATIONS_API, headers=headers)
    assert list_int.status_code == 200
    assert len(list_int.json()) == 1

    query_counter.reset()
    with query_counter.assert_max_queries(4):
        list_pub = await client.get(PUBLICATIONS_API, headers=headers)
    assert list_pub.status_code == 200
    assert list_pub.json()["total"] == 2

    # Deleting integration preserves publication history (ON DELETE SET NULL)
    deleted = await client.delete(f"{INTEGRATIONS_API}/{ig['id']}", headers=headers)
    assert deleted.status_code == 204
    after_delete = await client.get(PUBLICATIONS_API, headers=headers)
    assert after_delete.json()["total"] == 2
    assert after_delete.json()["items"][0]["integration_id"] is None

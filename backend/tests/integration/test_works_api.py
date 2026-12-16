"""Our Works portfolio API and N+1 tests on real PostgreSQL (specs/021-our-works)."""

import io
import uuid

import pytest
from httpx import AsyncClient
from PIL import Image

from tests.conftest import QueryCounter

pytestmark = pytest.mark.integration

ADMIN_API = "/api/v1/admin/works"
PUBLIC_API = "/api/v1/works"


async def _headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post("/api/v1/admin/auth/login", json={"password": "admin123"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (400, 500), color=(240, 180, 200)).save(buf, format="JPEG")
    return buf.getvalue()


async def _upload_media(client: AsyncClient, headers: dict[str, str]) -> str:
    resp = await client.post(
        "/api/v1/admin/media",
        files={"file": ("work.jpg", _jpeg_bytes(), "image/jpeg")},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return str(resp.json()["id"])


async def _create_product(
    client: AsyncClient, headers: dict[str, str], *, name: str, is_active: bool = True
) -> dict[str, object]:
    resp = await client.post(
        "/api/v1/admin/catalog/products",
        json={
            "name": name,
            "price_kopecks": 125_000,
            "is_active": is_active,
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return dict(resp.json())


async def test_works_admin_endpoints_require_auth(client: AsyncClient) -> None:
    wid = uuid.uuid4()
    calls = [
        client.get(ADMIN_API),
        client.post(ADMIN_API, json={"title": "Тест", "media_ids": []}),
        client.get(f"{ADMIN_API}/{wid}"),
        client.patch(f"{ADMIN_API}/{wid}", json={"title": "Тест"}),
        client.delete(f"{ADMIN_API}/{wid}"),
    ]
    for call in calls:
        resp = await call
        assert resp.status_code == 401
        assert resp.json()["code"] == "unauthorized"


async def test_works_lifecycle_and_product_linking(client: AsyncClient) -> None:
    headers = await _headers(client)
    media_id = await _upload_media(client, headers)
    prod = await _create_product(client, headers, name="Ніжний рожевий фонтан")
    prod_id = str(prod["id"])
    prod_slug = str(prod["slug"])

    # Validation: 0 photos -> 422 invalid_work
    bad_empty = await client.post(
        ADMIN_API,
        json={"title": "Без фото", "media_ids": []},
        headers=headers,
    )
    assert bad_empty.status_code == 422
    assert bad_empty.json()["code"] == "invalid_work"

    # Unknown media / product -> 422
    bad_media = await client.post(
        ADMIN_API,
        json={"title": "Невідоме фото", "media_ids": [str(uuid.uuid4())]},
        headers=headers,
    )
    assert bad_media.status_code == 422
    assert bad_media.json()["code"] == "unknown_media_assets"

    bad_prod = await client.post(
        ADMIN_API,
        json={
            "title": "Невідомий товар",
            "media_ids": [media_id],
            "product_ids": [str(uuid.uuid4())],
        },
        headers=headers,
    )
    assert bad_prod.status_code == 422
    assert bad_prod.json()["code"] == "unknown_products"

    # Create active and hidden works
    created = await client.post(
        ADMIN_API,
        json={
            "title": "Фотозона в ресторані",
            "description": "Живе фото з дня народження",
            "media_ids": [media_id],
            "product_ids": [prod_id],
            "is_active": True,
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    work = created.json()
    assert work["slug"] == "fotozona-v-restorani"
    assert len(work["images"]) == 1
    assert [p["id"] for p in work["products"]] == [prod_id]

    hidden = await client.post(
        ADMIN_API,
        json={
            "title": "Чернетка роботи",
            "media_ids": [media_id],
            "product_ids": [prod_id],
            "is_active": False,
        },
        headers=headers,
    )
    assert hidden.status_code == 201

    # Public list returns only active work
    pub = await client.get(PUBLIC_API)
    assert pub.status_code == 200
    assert pub.json()["total"] == 1
    assert pub.json()["items"][0]["id"] == work["id"]

    # Product page endpoint returns only active linked works
    by_prod = await client.get(f"{PUBLIC_API}/by-product/{prod_slug}")
    assert by_prod.status_code == 200
    assert [w["id"] for w in by_prod.json()] == [work["id"]]

    # Update & delete
    patched = await client.patch(
        f"{ADMIN_API}/{work['id']}",
        json={"title": "Оновлена фотозона", "is_active": False},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["title"] == "Оновлена фотозона"
    assert (await client.get(f"{PUBLIC_API}/by-product/{prod_slug}")).json() == []

    deleted = await client.delete(f"{ADMIN_API}/{work['id']}", headers=headers)
    assert deleted.status_code == 204
    missing = await client.get(f"{ADMIN_API}/{work['id']}", headers=headers)
    assert missing.status_code == 404


async def test_works_queries_have_no_n_plus_one(
    client: AsyncClient, query_counter: QueryCounter
) -> None:
    headers = await _headers(client)
    media_id = await _upload_media(client, headers)
    prod = await _create_product(client, headers, name="Композиція для тесту N+1")
    prod_id = str(prod["id"])
    prod_slug = str(prod["slug"])

    for idx in range(12):
        resp = await client.post(
            ADMIN_API,
            json={
                "title": f"Робота #{idx + 1}",
                "media_ids": [media_id],
                "product_ids": [prod_id],
                "is_active": True,
            },
            headers=headers,
        )
        assert resp.status_code == 201

    query_counter.reset()
    with query_counter.assert_max_queries(8):
        pub = await client.get(PUBLIC_API, params={"limit": 24})
    assert pub.status_code == 200
    assert pub.json()["total"] == 12

    query_counter.reset()
    with query_counter.assert_max_queries(8):
        by_prod = await client.get(f"{PUBLIC_API}/by-product/{prod_slug}")
    assert by_prod.status_code == 200
    assert len(by_prod.json()) == 12

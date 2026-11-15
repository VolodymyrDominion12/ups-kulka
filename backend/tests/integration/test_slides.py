"""Home slider on real PostgreSQL (specs/018-home-slider)."""

import io
import uuid

import pytest
from httpx import AsyncClient
from PIL import Image

from tests.conftest import QueryCounter
from ups_kulka.container import Container
from ups_kulka.modules.banners.domain.slides import HomeSlide

pytestmark = pytest.mark.integration

ADMIN = "/api/v1/admin/slides"
HOME = "/api/v1/storefront/home-slides"


async def _headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post("/api/v1/admin/auth/login", json={"password": "admin123"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


async def _photo(client: AsyncClient, headers: dict[str, str]) -> str:
    buf = io.BytesIO()
    Image.new("RGB", (600, 900), color=(245, 222, 222)).save(buf, format="JPEG")
    resp = await client.post(
        "/api/v1/admin/media",
        files={"file": ("slide.jpg", buf.getvalue(), "image/jpeg")},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return str(resp.json()["id"])


async def test_admin_endpoints_require_auth(client: AsyncClient) -> None:
    some_id = uuid.uuid4()
    calls = [
        client.get(ADMIN),
        client.post(ADMIN, json={"headline": "x", "media_id": str(some_id)}),
        client.patch(f"{ADMIN}/{some_id}", json={"is_active": False}),
        client.post(f"{ADMIN}/reorder", json={"ids": []}),
        client.delete(f"{ADMIN}/{some_id}"),
    ]
    for call in calls:
        assert (await call).status_code == 401


async def test_slider_lifecycle(client: AsyncClient) -> None:
    headers = await _headers(client)
    assert (await client.get(HOME)).json() == []

    photo = await _photo(client, headers)
    first = await client.post(
        ADMIN,
        json={
            "eyebrow": "Для неї",
            "headline": "Кульки, що *закохують*",
            "media_id": photo,
            "cta_label": "Обрати",
            "cta_url": "/kulky/dlia-nei",
            "tone": "blush",
        },
        headers=headers,
    )
    assert first.status_code == 201, first.text
    second = await client.post(
        ADMIN, json={"headline": "Для малюка", "media_id": photo, "tone": "sky"}, headers=headers
    )
    first_id, second_id = first.json()["id"], second.json()["id"]
    assert [first.json()["position"], second.json()["position"]] == [0, 1]

    home = await client.get(HOME)
    assert "no-store" in home.headers["cache-control"]
    body = home.json()
    assert [s["headline"] for s in body] == ["Кульки, що *закохують*", "Для малюка"]
    assert body[0]["image"]["variants"]

    reordered = await client.post(
        f"{ADMIN}/reorder", json={"ids": [second_id, first_id]}, headers=headers
    )
    assert reordered.status_code == 200, reordered.text
    assert [s["id"] for s in reordered.json()] == [second_id, first_id]

    off = await client.patch(f"{ADMIN}/{second_id}", json={"is_active": False}, headers=headers)
    assert off.json()["is_active"] is False
    assert [s["id"] for s in (await client.get(HOME)).json()] == [first_id]

    assert (await client.delete(f"{ADMIN}/{first_id}", headers=headers)).status_code == 204
    assert (await client.get(HOME)).json() == []
    listing = (await client.get(ADMIN, headers=headers)).json()
    assert listing["total"] == 1


async def test_validation_errors(client: AsyncClient) -> None:
    headers = await _headers(client)
    photo = await _photo(client, headers)

    missing = await client.post(
        ADMIN, json={"headline": "x", "media_id": str(uuid.uuid4())}, headers=headers
    )
    assert missing.json()["code"] == "banner_image_not_found"

    bad_link = await client.post(
        ADMIN,
        json={"headline": "x", "media_id": photo, "cta_label": "a", "cta_url": "javascript:x"},
        headers=headers,
    )
    assert bad_link.json()["code"] == "invalid_banner_link"

    bad_tone = await client.post(
        ADMIN, json={"headline": "x", "media_id": photo, "tone": "neon"}, headers=headers
    )
    assert bad_tone.status_code == 422

    bad_order = await client.post(
        f"{ADMIN}/reorder", json={"ids": [str(uuid.uuid4())]}, headers=headers
    )
    assert bad_order.json()["code"] == "invalid_slide_order"


@pytest.mark.parametrize("count", [1, 10])
async def test_query_count_is_constant(
    container: Container, query_counter: QueryCounter, count: int
) -> None:
    async with container.banners.uow() as uow:
        for i in range(count):
            await uow.slides.add(
                HomeSlide.create(headline=f"s{i}", media_id=uuid.uuid4(), position=i)
            )
        await uow.commit()
    use_case = container.banners.get_home_slides()

    with query_counter.assert_max_queries(2):  # slides + one batch media lookup
        await use_case()

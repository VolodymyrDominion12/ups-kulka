"""Customer holiday calendar API on real PostgreSQL (specs/019-customer-holidays)."""

import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from httpx import AsyncClient

from ups_kulka.container import Container

pytestmark = pytest.mark.integration

API = "/api/v1/admin/customer-events"
TODAY = datetime.now(ZoneInfo("Europe/Kyiv")).date()


async def _headers(client: AsyncClient) -> dict[str, str]:
    resp = await client.post("/api/v1/admin/auth/login", json={"password": "admin123"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _body(**overrides: object) -> dict[str, object]:
    body: dict[str, object] = {
        "customer_name": "Олена",
        "customer_phone": "093 111 22 33",
        "event_type": "birthday_adult",
        "title": "ДН Олени",
        # 2020 is a leap year, so any month/day fits.
        "event_date": (TODAY + timedelta(days=5)).replace(year=2020).isoformat(),
    }
    body.update(overrides)
    return body


async def test_all_endpoints_require_auth(client: AsyncClient) -> None:
    some_id = uuid.uuid4()
    calls = [
        client.get(API),
        client.get(f"{API}/upcoming"),
        client.post(API, json=_body()),
        client.patch(f"{API}/{some_id}", json={"title": "x"}),
        client.delete(f"{API}/{some_id}"),
        client.post(f"{API}/{some_id}/action", json={"action": "contacted"}),
    ]
    for call in calls:
        resp = await call
        assert resp.status_code == 401
        assert resp.json()["code"] == "unauthorized"


@pytest.mark.parametrize(
    ("overrides", "code"),
    [
        ({"customer_phone": "123"}, "invalid_phone"),
        ({"event_type": "birthday_child"}, "consent_required"),
        ({"title": "  "}, "invalid_customer_event"),
    ],
)
async def test_create_validation_errors(
    client: AsyncClient, overrides: dict[str, object], code: str
) -> None:
    resp = await client.post(API, json=_body(**overrides), headers=await _headers(client))
    assert resp.status_code == 422
    assert resp.json()["code"] == code


async def test_lifecycle(client: AsyncClient) -> None:
    headers = await _headers(client)
    order_id = str(uuid.uuid4())
    created = await client.post(
        API,
        json=_body(
            event_type="birthday_child",
            consent_confirmed=True,
            title="ДН Софійки",
            note="5 років",
            source_order_id=order_id,
            source_order_number=1042,
            source_order_total_kopecks=125_000,
            source_items_summary="Арка рожева × 1",
        ),
        headers=headers,
    )
    assert created.status_code == 201, created.text
    event = created.json()
    assert event["customer_phone"] == "+380931112233"
    assert (event["days_until"], event["is_due"], event["status"]) == (5, True, "new")
    assert event["source_order_number"] == 1042
    assert event["consent_confirmed_at"] is not None

    by_order = await client.get(API, params={"source_order_id": order_id}, headers=headers)
    assert [e["id"] for e in by_order.json()["items"]] == [event["id"]]

    marked = await client.post(
        f"{API}/{event['id']}/action", json={"action": "contacted"}, headers=headers
    )
    assert marked.json()["status"] == "contacted"
    bad = await client.post(f"{API}/{event['id']}/action", json={"action": "x"}, headers=headers)
    assert (bad.status_code, bad.json()["code"]) == (422, "invalid_event_action")

    patched = await client.patch(
        f"{API}/{event['id']}", json={"title": "ДН Софії", "reminder_days": 14}, headers=headers
    )
    assert (patched.json()["title"], patched.json()["reminder_days"]) == ("ДН Софії", 14)

    assert (await client.delete(f"{API}/{event['id']}", headers=headers)).status_code == 204
    listed = await client.get(API, headers=headers)
    assert listed.json()["total"] == 0
    missing = await client.patch(f"{API}/{event['id']}", json={"title": "x"}, headers=headers)
    assert (missing.status_code, missing.json()["code"]) == (404, "customer_event_not_found")


async def test_upcoming_sorted_and_bounded(client: AsyncClient) -> None:
    headers = await _headers(client)
    one_off = (TODAY + timedelta(days=3)).isoformat()
    later = (TODAY + timedelta(days=20)).isoformat()
    outside = (TODAY + timedelta(days=45)).isoformat()
    for title, day in (("Пізніше", later), ("Скоро", one_off), ("Поза вікном", outside)):
        resp = await client.post(
            API, json=_body(title=title, event_date=day, repeats_yearly=False), headers=headers
        )
        assert resp.status_code == 201, resp.text
    upcoming = await client.get(f"{API}/upcoming", params={"days": 30}, headers=headers)
    assert [e["title"] for e in upcoming.json()] == ["Скоро", "Пізніше"]
    assert [e["days_until"] for e in upcoming.json()] == [3, 20]
    too_long = await client.get(f"{API}/upcoming", params={"days": 91}, headers=headers)
    assert too_long.status_code == 422


async def test_facade_deletes_by_phone(client: AsyncClient, container: Container) -> None:
    headers = await _headers(client)
    await client.post(API, json=_body(), headers=headers)
    await client.post(API, json=_body(customer_phone="0671234567"), headers=headers)
    assert await container.customer_events.facade().delete_by_phone("093 111 22 33") == 1
    listed = await client.get(API, headers=headers)
    assert [e["customer_phone"] for e in listed.json()["items"]] == ["+380671234567"]

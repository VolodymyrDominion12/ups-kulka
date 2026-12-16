"""Customer holiday calendar on real PostgreSQL (specs/019-customer-holidays)."""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from tests.conftest import QueryCounter
from tests.fakes.customer_events import FakeEventsAdminGuard
from ups_kulka.modules.customer_events.application.dto import (
    CustomerEventFilters,
    ListCustomerEventsQuery,
    ListUpcomingEventsQuery,
)
from ups_kulka.modules.customer_events.application.use_cases.manage_events import (
    ListCustomerEvents,
    ListUpcomingCustomerEvents,
)
from ups_kulka.modules.customer_events.domain.entities import (
    CustomerEvent,
    EventAction,
    EventType,
)
from ups_kulka.modules.customer_events.infrastructure.uow import (
    SqlAlchemyCustomerEventsUnitOfWork,
)
from ups_kulka.shared.application.pagination import PageRequest
from ups_kulka.shared.infrastructure.db import create_session_factory

pytestmark = pytest.mark.integration

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)


def _event(**overrides: object) -> CustomerEvent:
    values: dict[str, object] = {
        "customer_name": "Олена",
        "customer_phone": "0931112233",
        "event_type": EventType.BIRTHDAY_ADULT,
        "title": "ДН Олени",
        "event_date": date(2025, 12, 20),
        "now": NOW,
    }
    values.update(overrides)
    return CustomerEvent.create(**values)  # type: ignore[arg-type]


@pytest.fixture
def uow_factory(engine: AsyncEngine, clean_db: None) -> SqlAlchemyCustomerEventsUnitOfWork:
    factory = create_session_factory(engine=engine)
    return lambda: SqlAlchemyCustomerEventsUnitOfWork(factory)  # type: ignore[return-value]


async def _save(uow_factory, *events: CustomerEvent) -> None:  # type: ignore[no-untyped-def]
    async with uow_factory() as uow:
        for event in events:
            await uow.events.add(event)
        await uow.commit()


async def test_round_trip_and_action(uow_factory) -> None:  # type: ignore[no-untyped-def]
    event = _event(
        event_type=EventType.BIRTHDAY_CHILD,
        consent_confirmed=True,
        note="5 років",
        source_order_number=1042,
        source_order_total_kopecks=125_000,
        source_items_summary="Арка × 1",
    )
    await _save(uow_factory, event)
    marked = event.record_action(EventAction.CONTACTED, occurrence_date=date(2026, 12, 20), now=NOW)
    async with uow_factory() as uow:
        await uow.events.update(marked)
        await uow.commit()
    async with uow_factory() as uow:
        loaded = await uow.events.get(event.id)
    assert loaded == marked


async def test_search_filters_and_delete_by_phone(uow_factory) -> None:  # type: ignore[no-untyped-def]
    sofia = _event(
        title="ДН Софійки 100%", event_type=EventType.BIRTHDAY_CHILD, consent_confirmed=True
    )
    igor = _event(
        customer_name="Ігор",
        customer_phone="0671234567",
        title="8 березня",
        event_date=date(2020, 3, 8),
    )
    await _save(uow_factory, sofia, igor)

    async def titles(**filters: object) -> list[str]:
        async with uow_factory() as uow:
            page = await uow.events.list_page(
                CustomerEventFilters(**filters),  # type: ignore[arg-type]
                PageRequest(limit=10),
            )
        return [e.title for e in page.items]

    assert await titles() == ["8 березня", "ДН Софійки 100%"]
    assert await titles(q="ігор") == ["8 березня"]
    assert await titles(q="067 123", q_digits="067123") == ["8 березня"]
    assert await titles(q="999", q_digits="999") == []
    assert await titles(q="100%") == ["ДН Софійки 100%"]
    assert await titles(q="1%") == []
    assert await titles(event_type="birthday_child") == ["ДН Софійки 100%"]
    assert await titles(month=3) == ["8 березня"]

    async with uow_factory() as uow:
        assert await uow.events.delete_by_phone("+380931112233") == 1
        await uow.commit()
    assert await titles() == ["8 березня"]


@pytest.mark.parametrize("count", [1, 12])
async def test_list_and_upcoming_use_two_queries(
    uow_factory,
    query_counter: QueryCounter,
    count: int,  # type: ignore[no-untyped-def]
) -> None:
    events = [
        _event(title=f"Подія {i}", event_date=date(2020, 12, 16 + i % 10)) for i in range(count)
    ]
    events.append(_event(title="Разова", event_date=date(2026, 12, 30), repeats_yearly=False))
    await _save(uow_factory, *events)
    deps = {"uow_factory": uow_factory, "auth": FakeEventsAdminGuard(), "clock": lambda: NOW}

    with query_counter.assert_max_queries(2):
        page = await ListCustomerEvents(**deps)(  # type: ignore[arg-type]
            ListCustomerEventsQuery(limit=100, auth_token="good")
        )
    assert page.total == count + 1

    with query_counter.assert_max_queries(2):
        upcoming = await ListUpcomingCustomerEvents(**deps)(  # type: ignore[arg-type]
            ListUpcomingEventsQuery(days=30, auth_token="good")
        )
    assert len(upcoming) == count + 1
    assert [e.next_occurrence for e in upcoming] == sorted(e.next_occurrence for e in upcoming)  # type: ignore[type-var]

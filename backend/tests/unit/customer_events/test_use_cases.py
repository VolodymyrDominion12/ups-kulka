import uuid
from datetime import UTC, date, datetime

import pytest

from tests.fakes.customer_events import FakeCustomerEventsUow, FakeEventsAdminGuard
from ups_kulka.modules.customer_events.application.dto import (
    CreateCustomerEventCommand,
    CustomerEventFilters,
    DeleteCustomerEventCommand,
    ListCustomerEventsQuery,
    ListUpcomingEventsQuery,
    RecordEventActionCommand,
    UpdateCustomerEventCommand,
)
from ups_kulka.modules.customer_events.application.use_cases.manage_events import (
    CreateCustomerEvent,
    DeleteCustomerEvent,
    ListCustomerEvents,
    ListUpcomingCustomerEvents,
    RecordCustomerEventAction,
    UpdateCustomerEvent,
)
from ups_kulka.modules.customer_events.domain.errors import (
    ConsentRequired,
    CustomerEventNotFound,
    InvalidCustomerEvent,
    InvalidEventAction,
)
from ups_kulka.shared.domain.errors import UnauthorizedError
from ups_kulka.shared.domain.phone import InvalidPhone

# 15 December 2026, noon in Kyiv.
NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)
TODAY = date(2026, 12, 15)


class Clock:
    def __init__(self, now: datetime = NOW) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def uow() -> FakeCustomerEventsUow:
    return FakeCustomerEventsUow()


def deps(uow: FakeCustomerEventsUow, clock: Clock | None = None) -> dict[str, object]:
    return {"uow_factory": uow, "auth": FakeEventsAdminGuard(), "clock": clock or Clock()}


def command(**overrides: object) -> CreateCustomerEventCommand:
    values: dict[str, object] = {
        "customer_name": "Олена",
        "customer_phone": "093 111 22 33",
        "event_type": "birthday_adult",
        "title": "ДН Олени",
        "event_date": date(2025, 12, 20),
        "auth_token": "good",
    }
    values.update(overrides)
    return CreateCustomerEventCommand(**values)  # type: ignore[arg-type]


async def create(uow: FakeCustomerEventsUow, **overrides: object) -> uuid.UUID:
    dto = await CreateCustomerEvent(**deps(uow))(command(**overrides))  # type: ignore[arg-type]
    return dto.id


async def test_create_from_order_keeps_snapshot_and_computes_next(
    uow: FakeCustomerEventsUow,
) -> None:
    order_id = uuid.uuid4()
    dto = await CreateCustomerEvent(**deps(uow))(  # type: ignore[arg-type]
        command(
            source_order_id=order_id,
            source_order_number=1042,
            source_order_total_kopecks=125_000,
            source_items_summary="Арка рожева × 1",
        )
    )
    assert uow.committed
    assert dto.customer_phone == "+380931112233"
    assert (dto.source_order_number, dto.source_order_total_kopecks) == (1042, 125_000)
    assert dto.next_occurrence == date(2026, 12, 20)
    assert (dto.days_until, dto.is_due, dto.status) == (5, True, "new")


async def test_all_use_cases_require_admin(uow: FakeCustomerEventsUow) -> None:
    event_id = uuid.uuid4()
    calls = [
        CreateCustomerEvent(**deps(uow))(command(auth_token=None)),  # type: ignore[arg-type]
        UpdateCustomerEvent(**deps(uow))(UpdateCustomerEventCommand(event_id)),  # type: ignore[arg-type]
        DeleteCustomerEvent(**deps(uow))(DeleteCustomerEventCommand(event_id)),  # type: ignore[arg-type]
        ListCustomerEvents(**deps(uow))(ListCustomerEventsQuery()),  # type: ignore[arg-type]
        ListUpcomingCustomerEvents(**deps(uow))(ListUpcomingEventsQuery()),  # type: ignore[arg-type]
        RecordCustomerEventAction(**deps(uow))(  # type: ignore[arg-type]
            RecordEventActionCommand(event_id, "contacted")
        ),
    ]
    for call in calls:
        with pytest.raises(UnauthorizedError):
            await call


async def test_create_validations(uow: FakeCustomerEventsUow) -> None:
    use_case = CreateCustomerEvent(**deps(uow))  # type: ignore[arg-type]
    with pytest.raises(InvalidPhone):
        await use_case(command(customer_phone="12"))
    with pytest.raises(ConsentRequired):
        await use_case(command(event_type="birthday_child"))
    with pytest.raises(InvalidCustomerEvent):
        await use_case(command(title=""))
    with pytest.raises(InvalidCustomerEvent):
        await use_case(command(event_type="wedding"))
    assert not uow.store


async def test_update_changes_fields_and_recomputes(uow: FakeCustomerEventsUow) -> None:
    event_id = await create(uow)
    dto = await UpdateCustomerEvent(**deps(uow))(  # type: ignore[arg-type]
        UpdateCustomerEventCommand(
            event_id,
            changes={"event_date": date(2020, 1, 10), "event_type": "holiday", "title": "Свято"},
            auth_token="good",
        )
    )
    assert (dto.next_occurrence, dto.event_type, dto.title) == (
        date(2027, 1, 10),
        "holiday",
        "Свято",
    )


async def test_update_and_delete_unknown_event_is_404(uow: FakeCustomerEventsUow) -> None:
    with pytest.raises(CustomerEventNotFound):
        await UpdateCustomerEvent(**deps(uow))(  # type: ignore[arg-type]
            UpdateCustomerEventCommand(uuid.uuid4(), {"title": "x"}, auth_token="good")
        )
    with pytest.raises(CustomerEventNotFound):
        await DeleteCustomerEvent(**deps(uow))(  # type: ignore[arg-type]
            DeleteCustomerEventCommand(uuid.uuid4(), auth_token="good")
        )


async def test_delete_removes_event(uow: FakeCustomerEventsUow) -> None:
    event_id = await create(uow)
    await DeleteCustomerEvent(**deps(uow))(  # type: ignore[arg-type]
        DeleteCustomerEventCommand(event_id, auth_token="good")
    )
    assert event_id not in uow.store


async def test_action_is_for_current_occurrence_only(uow: FakeCustomerEventsUow) -> None:
    event_id = await create(uow)
    dto = await RecordCustomerEventAction(**deps(uow))(  # type: ignore[arg-type]
        RecordEventActionCommand(event_id, "contacted", auth_token="good")
    )
    assert dto.status == "contacted"

    next_year = Clock(datetime(2026, 12, 21, 10, tzinfo=UTC))
    listed = await ListCustomerEvents(**deps(uow, next_year))(  # type: ignore[arg-type]
        ListCustomerEventsQuery(auth_token="good")
    )
    assert listed.items[0].next_occurrence == date(2027, 12, 20)
    assert listed.items[0].status == "new"


async def test_action_new_resets_and_bad_action_rejected(uow: FakeCustomerEventsUow) -> None:
    event_id = await create(uow)
    use_case = RecordCustomerEventAction(**deps(uow))  # type: ignore[arg-type]
    await use_case(RecordEventActionCommand(event_id, "ordered", auth_token="good"))
    dto = await use_case(RecordEventActionCommand(event_id, "new", auth_token="good"))
    assert dto.status == "new"
    with pytest.raises(InvalidEventAction):
        await use_case(RecordEventActionCommand(event_id, "maybe", auth_token="good"))
    with pytest.raises(CustomerEventNotFound):
        await use_case(RecordEventActionCommand(uuid.uuid4(), "ordered", auth_token="good"))


async def test_upcoming_window_and_order(uow: FakeCustomerEventsUow) -> None:
    await create(uow, title="Сьогодні", event_date=date(2019, 12, 15))
    await create(uow, title="Січень", event_date=date(2018, 1, 10))
    await create(uow, title="Поза вікном", event_date=date(2018, 2, 1))
    await create(uow, title="Одноразове", event_date=date(2026, 12, 25), repeats_yearly=False)
    await create(uow, title="Минуле", event_date=date(2026, 12, 1), repeats_yearly=False)
    result = await ListUpcomingCustomerEvents(**deps(uow))(  # type: ignore[arg-type]
        ListUpcomingEventsQuery(days=30, auth_token="good")
    )
    assert [(e.title, e.days_until) for e in result] == [
        ("Сьогодні", 0),
        ("Одноразове", 10),
        ("Січень", 26),
    ]
    assert result[0].is_due


async def test_upcoming_feb_29_in_common_year(uow: FakeCustomerEventsUow) -> None:
    await create(uow, title="Високосний", event_date=date(2024, 2, 29))
    clock = Clock(datetime(2027, 2, 20, 10, tzinfo=UTC))
    result = await ListUpcomingCustomerEvents(**deps(uow, clock))(  # type: ignore[arg-type]
        ListUpcomingEventsQuery(days=30, auth_token="good")
    )
    assert [e.next_occurrence for e in result] == [date(2027, 2, 28)]


async def test_upcoming_validates_bounds(uow: FakeCustomerEventsUow) -> None:
    use_case = ListUpcomingCustomerEvents(**deps(uow))  # type: ignore[arg-type]
    for query in (
        ListUpcomingEventsQuery(days=0, auth_token="good"),
        ListUpcomingEventsQuery(days=91, auth_token="good"),
        ListUpcomingEventsQuery(limit=101, auth_token="good"),
    ):
        with pytest.raises(InvalidCustomerEvent):
            await use_case(query)


async def test_past_one_off_stays_in_list(uow: FakeCustomerEventsUow) -> None:
    await create(uow, title="Минуле", event_date=date(2026, 12, 1), repeats_yearly=False)
    page = await ListCustomerEvents(**deps(uow))(  # type: ignore[arg-type]
        ListCustomerEventsQuery(auth_token="good")
    )
    assert [(e.title, e.next_occurrence, e.days_until) for e in page.items] == [
        ("Минуле", None, None)
    ]


async def test_list_filters_and_phone_search(uow: FakeCustomerEventsUow) -> None:
    await create(uow, title="ДН Софійки", event_type="birthday_child", consent_confirmed=True)
    await create(uow, customer_name="Ігор", customer_phone="0671234567", title="8 березня")
    use_case = ListCustomerEvents(**deps(uow))  # type: ignore[arg-type]

    async def titles(**filters: object) -> list[str]:
        page = await use_case(
            ListCustomerEventsQuery(
                filters=CustomerEventFilters(**filters),  # type: ignore[arg-type]
                auth_token="good",
            )
        )
        return [e.title for e in page.items]

    assert await titles(q="067 123") == ["8 березня"]
    assert await titles(q="софій") == ["ДН Софійки"]
    assert await titles(event_type="birthday_child") == ["ДН Софійки"]
    assert await titles(month=12) == ["8 березня", "ДН Софійки"]
    with pytest.raises(InvalidCustomerEvent):
        await titles(month=13)
    with pytest.raises(InvalidCustomerEvent):
        await titles(event_type="wedding")

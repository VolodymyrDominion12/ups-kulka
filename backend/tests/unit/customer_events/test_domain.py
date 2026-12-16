import uuid
from datetime import UTC, date, datetime

import pytest

from ups_kulka.modules.customer_events.domain.entities import (
    CustomerEvent,
    EventAction,
    EventType,
    is_due,
    next_occurrence,
)
from ups_kulka.modules.customer_events.domain.errors import (
    ConsentRequired,
    InvalidCustomerEvent,
    InvalidReminderDays,
)
from ups_kulka.shared.domain.phone import InvalidPhone

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=UTC)


def make(**overrides: object) -> CustomerEvent:
    values: dict[str, object] = {
        "customer_name": "Олена",
        "customer_phone": "093 111 22 33",
        "event_type": EventType.BIRTHDAY_ADULT,
        "title": "День народження Олени",
        "event_date": date(2025, 12, 20),
        "now": NOW,
    }
    values.update(overrides)
    return CustomerEvent.create(**values)  # type: ignore[arg-type]


# --- next_occurrence -------------------------------------------------------


def test_yearly_event_later_this_year() -> None:
    assert next_occurrence(date(2020, 12, 20), repeats_yearly=True, today=date(2026, 12, 15)) == (
        date(2026, 12, 20)
    )


def test_yearly_event_already_passed_moves_to_next_year() -> None:
    assert next_occurrence(date(2025, 3, 8), repeats_yearly=True, today=date(2026, 3, 9)) == (
        date(2027, 3, 8)
    )


def test_yearly_event_today_is_today() -> None:
    today = date(2026, 12, 15)
    assert next_occurrence(date(2019, 12, 15), repeats_yearly=True, today=today) == today


def test_end_of_year_wraps_to_january() -> None:
    assert next_occurrence(date(2024, 1, 2), repeats_yearly=True, today=date(2026, 12, 31)) == (
        date(2027, 1, 2)
    )


def test_feb_29_becomes_feb_28_in_common_year() -> None:
    assert next_occurrence(date(2024, 2, 29), repeats_yearly=True, today=date(2027, 2, 1)) == (
        date(2027, 2, 28)
    )


def test_feb_29_stays_in_leap_year() -> None:
    assert next_occurrence(date(2024, 2, 29), repeats_yearly=True, today=date(2028, 2, 1)) == (
        date(2028, 2, 29)
    )


def test_one_off_event_in_future_and_past() -> None:
    today = date(2026, 12, 15)
    assert next_occurrence(date(2026, 12, 20), repeats_yearly=False, today=today) == date(
        2026, 12, 20
    )
    assert next_occurrence(date(2026, 12, 1), repeats_yearly=False, today=today) is None


@pytest.mark.parametrize(
    ("days_until", "reminder", "expected"),
    [(0, 7, True), (7, 7, True), (8, 7, False), (-1, 7, False)],
)
def test_is_due(days_until: int, reminder: int, expected: bool) -> None:
    assert is_due(days_until, reminder) is expected


# --- create / update -------------------------------------------------------


def test_create_normalizes_and_derives_month_day() -> None:
    event = make(title="  ДН  ", note="  рожеві  ")
    assert event.customer_phone.value == "+380931112233"
    assert (event.title, event.note) == ("ДН", "рожеві")
    assert (event.event_month, event.event_day) == (12, 20)
    assert event.reminder_days == 7
    assert event.repeats_yearly is True


@pytest.mark.parametrize("field", ["title", "customer_name"])
def test_blank_required_text_is_rejected(field: str) -> None:
    with pytest.raises(InvalidCustomerEvent):
        make(**{field: "   "})


def test_too_long_title_is_rejected() -> None:
    with pytest.raises(InvalidCustomerEvent):
        make(title="x" * 161)


def test_bad_phone_is_rejected() -> None:
    with pytest.raises(InvalidPhone):
        make(customer_phone="123")


def test_reminder_days_must_be_allowed() -> None:
    with pytest.raises(InvalidReminderDays):
        make(reminder_days=5)


def test_child_birthday_requires_consent() -> None:
    with pytest.raises(ConsentRequired):
        make(event_type=EventType.BIRTHDAY_CHILD)
    event = make(event_type=EventType.BIRTHDAY_CHILD, consent_confirmed=True)
    assert event.consent_confirmed_at == NOW


def test_negative_order_total_is_rejected() -> None:
    with pytest.raises(InvalidCustomerEvent):
        make(source_order_total_kopecks=-1)


def test_items_summary_is_truncated() -> None:
    assert len(make(source_items_summary="а" * 600).source_items_summary) == 500


def test_update_recomputes_month_and_keeps_identity() -> None:
    event = make()
    later = datetime(2026, 12, 16, tzinfo=UTC)
    updated = event.update(event_date=date(2020, 3, 8), title="8 березня", now=later)
    assert updated.id == event.id
    assert (updated.event_month, updated.event_day) == (3, 8)
    assert updated.created_at == event.created_at
    assert updated.updated_at == later


def test_update_to_child_birthday_needs_consent() -> None:
    with pytest.raises(ConsentRequired):
        make().update(event_type=EventType.BIRTHDAY_CHILD, now=NOW)


def test_update_keeps_existing_consent() -> None:
    event = make(event_type=EventType.BIRTHDAY_CHILD, consent_confirmed=True)
    assert event.update(title="ДН Софійки", now=NOW).consent_confirmed_at == NOW


def test_update_rejects_unknown_fields() -> None:
    with pytest.raises(ValueError, match="Unknown customer event fields"):
        make().update(nonsense=1, now=NOW)


# --- actions ---------------------------------------------------------------


def test_action_applies_only_to_its_occurrence() -> None:
    event = make(event_date=date(2020, 12, 20))
    this_year = date(2026, 12, 20)
    marked = event.record_action(EventAction.CONTACTED, occurrence_date=this_year, now=NOW)
    assert marked.occurrence_status(this_year) is EventAction.CONTACTED
    assert marked.occurrence_status(date(2027, 12, 20)) is EventAction.NEW
    assert marked.last_action_at == NOW


def test_new_action_clears_mark() -> None:
    event = make().record_action(EventAction.ORDERED, occurrence_date=date(2026, 12, 20), now=NOW)
    cleared = event.record_action(EventAction.NEW, occurrence_date=date(2026, 12, 20), now=NOW)
    assert cleared.last_action is None
    assert cleared.occurrence_status(date(2026, 12, 20)) is EventAction.NEW


def test_status_without_occurrence_is_last_action_or_new() -> None:
    event = make()
    assert event.occurrence_status(None) is EventAction.NEW
    marked = event.record_action(EventAction.SKIPPED, occurrence_date=date(2025, 12, 20), now=NOW)
    assert marked.occurrence_status(None) is EventAction.SKIPPED


def test_explicit_id_is_kept() -> None:
    event_id = uuid.uuid4()
    assert make(event_id=event_id).id == event_id

"""Customer holiday calendar HTTP adapter (thin; specs/019-customer-holidays)."""

import uuid
from enum import Enum
from typing import Annotated, Any

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Header, Query, status

from ups_kulka.modules.customer_events.application.dto import (
    CustomerEventFilters,
    DeleteCustomerEventCommand,
    ListCustomerEventsQuery,
    ListUpcomingEventsQuery,
)
from ups_kulka.modules.customer_events.application.use_cases.manage_events import (
    MAX_UPCOMING_DAYS,
    CreateCustomerEvent,
    DeleteCustomerEvent,
    ListCustomerEvents,
    ListUpcomingCustomerEvents,
    RecordCustomerEventAction,
    UpdateCustomerEvent,
)
from ups_kulka.modules.customer_events.presentation.schemas import (
    CustomerEventActionIn,
    CustomerEventCreateIn,
    CustomerEventOut,
    CustomerEventPageOut,
    CustomerEventUpdateIn,
    EventTypeName,
)
from ups_kulka.shared.application.pagination import DEFAULT_LIMIT, MAX_LIMIT
from ups_kulka.shared.presentation.errors import ErrorOut

router = APIRouter(prefix="/api/v1/admin/customer-events")

_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorOut},
    404: {"model": ErrorOut},
    422: {"model": ErrorOut},
}
_TAGS: list[str | Enum] = ["admin-customer-events"]


@router.get("", responses=_ERRORS, tags=_TAGS)
@inject
async def list_customer_events(
    q: Annotated[str | None, Query(max_length=120)] = None,
    type: Annotated[EventTypeName | None, Query()] = None,
    month: Annotated[int | None, Query(ge=1, le=12)] = None,
    source_order_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ListCustomerEvents = Depends(Provide["customer_events.list_events"]),
) -> CustomerEventPageOut:
    filters = CustomerEventFilters(
        q=q, event_type=type, month=month, source_order_id=source_order_id
    )
    query = ListCustomerEventsQuery(filters, limit, offset, authorization)
    return CustomerEventPageOut.from_page(await use_case(query))


@router.get("/upcoming", responses=_ERRORS, tags=_TAGS)
@inject
async def list_upcoming_customer_events(
    days: Annotated[int, Query(ge=1, le=MAX_UPCOMING_DAYS)] = 30,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = MAX_LIMIT,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ListUpcomingCustomerEvents = Depends(Provide["customer_events.list_upcoming"]),
) -> list[CustomerEventOut]:
    query = ListUpcomingEventsQuery(days=days, limit=limit, auth_token=authorization)
    return [CustomerEventOut.from_dto(event) for event in await use_case(query)]


@router.post("", status_code=status.HTTP_201_CREATED, responses=_ERRORS, tags=_TAGS)
@inject
async def create_customer_event(
    body: CustomerEventCreateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: CreateCustomerEvent = Depends(Provide["customer_events.create_event"]),
) -> CustomerEventOut:
    return CustomerEventOut.from_dto(await use_case(body.to_command(authorization)))


@router.patch("/{event_id}", responses=_ERRORS, tags=_TAGS)
@inject
async def update_customer_event(
    event_id: uuid.UUID,
    body: CustomerEventUpdateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: UpdateCustomerEvent = Depends(Provide["customer_events.update_event"]),
) -> CustomerEventOut:
    return CustomerEventOut.from_dto(await use_case(body.to_command(event_id, authorization)))


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT, responses=_ERRORS, tags=_TAGS)
@inject
async def delete_customer_event(
    event_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: DeleteCustomerEvent = Depends(Provide["customer_events.delete_event"]),
) -> None:
    await use_case(DeleteCustomerEventCommand(event_id, authorization))


@router.post("/{event_id}/action", responses=_ERRORS, tags=_TAGS)
@inject
async def record_customer_event_action(
    event_id: uuid.UUID,
    body: CustomerEventActionIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: RecordCustomerEventAction = Depends(Provide["customer_events.record_action"]),
) -> CustomerEventOut:
    return CustomerEventOut.from_dto(await use_case(body.to_command(event_id, authorization)))

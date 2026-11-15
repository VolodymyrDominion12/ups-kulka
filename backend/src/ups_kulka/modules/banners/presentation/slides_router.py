"""Home slider HTTP adapter (thin, see backend/AGENTS.md; specs/018-home-slider)."""

import uuid
from enum import Enum
from typing import Annotated, Any

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Header, Query, Response, status

from ups_kulka.modules.banners.application.dto import ListSlidesQuery, SlideIdCommand
from ups_kulka.modules.banners.application.use_cases.home_slides import (
    CreateSlide,
    DeleteSlide,
    GetHomeSlides,
    ListSlides,
    ReorderSlides,
    UpdateSlide,
)
from ups_kulka.modules.banners.presentation.slide_schemas import (
    AdminSlideOut,
    AdminSlidePageOut,
    HomeSlideOut,
    SlideCreateIn,
    SlideReorderIn,
    SlideUpdateIn,
)
from ups_kulka.shared.application.pagination import DEFAULT_LIMIT, MAX_LIMIT
from ups_kulka.shared.presentation.errors import ErrorOut

router = APIRouter(prefix="/api/v1")

_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorOut},
    404: {"model": ErrorOut},
    422: {"model": ErrorOut},
}
_ADMIN = "/admin/slides"
_ADMIN_TAGS: list[str | Enum] = ["admin-slides"]

# The admin edits the slider live, so the storefront never serves a stale copy.
HOME_SLIDES_CACHE = "no-store"


@router.get("/storefront/home-slides", tags=["storefront-banners"])
@inject
async def get_home_slides(
    response: Response,
    use_case: GetHomeSlides = Depends(Provide["banners.get_home_slides"]),
) -> list[HomeSlideOut]:
    response.headers["Cache-Control"] = HOME_SLIDES_CACHE
    return [HomeSlideOut.from_dto(slide) for slide in await use_case()]


@router.get(_ADMIN, responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def list_slides(
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ListSlides = Depends(Provide["banners.list_slides"]),
) -> AdminSlidePageOut:
    query = ListSlidesQuery(limit=limit, offset=offset, auth_token=authorization)
    return AdminSlidePageOut.from_page(await use_case(query))


@router.post(_ADMIN, status_code=status.HTTP_201_CREATED, responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def create_slide(
    body: SlideCreateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: CreateSlide = Depends(Provide["banners.create_slide"]),
) -> AdminSlideOut:
    return AdminSlideOut.from_dto(await use_case(body.to_command(authorization)))


@router.post(_ADMIN + "/reorder", responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def reorder_slides(
    body: SlideReorderIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ReorderSlides = Depends(Provide["banners.reorder_slides"]),
) -> list[AdminSlideOut]:
    """Send every slide id in the new order."""
    return [AdminSlideOut.from_dto(s) for s in await use_case(body.to_command(authorization))]


@router.patch(_ADMIN + "/{slide_id}", responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def update_slide(
    slide_id: uuid.UUID,
    body: SlideUpdateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: UpdateSlide = Depends(Provide["banners.update_slide"]),
) -> AdminSlideOut:
    return AdminSlideOut.from_dto(await use_case(body.to_command(slide_id, authorization)))


@router.delete(
    _ADMIN + "/{slide_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRORS,
    tags=_ADMIN_TAGS,
)
@inject
async def delete_slide(
    slide_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: DeleteSlide = Depends(Provide["banners.delete_slide"]),
) -> None:
    await use_case(SlideIdCommand(slide_id, authorization))

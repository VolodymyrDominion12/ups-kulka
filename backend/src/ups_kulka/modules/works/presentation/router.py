"""Works HTTP adapter (thin, see backend/AGENTS.md)."""

import uuid
from enum import Enum
from typing import Annotated, Any

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Header, Query, status

from ups_kulka.modules.works.application.dto import (
    ListAdminWorksQuery,
    ListPublicWorksQuery,
    ListWorksByProductQuery,
    WorkIdCommand,
)
from ups_kulka.modules.works.application.use_cases.list_works import (
    ListAdminWorks,
    ListPublicWorks,
    ListWorksByProduct,
)
from ups_kulka.modules.works.application.use_cases.manage_works import (
    CreateWork,
    DeleteWork,
    GetAdminWork,
    UpdateWork,
)
from ups_kulka.modules.works.presentation.schemas import (
    WorkCreateIn,
    WorkOut,
    WorkPageOut,
    WorkUpdateIn,
)
from ups_kulka.shared.application.pagination import DEFAULT_LIMIT, MAX_LIMIT
from ups_kulka.shared.presentation.errors import ErrorOut

router = APIRouter(prefix="/api/v1")

_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorOut},
    404: {"model": ErrorOut},
    422: {"model": ErrorOut},
}
_ADMIN = "/admin/works"
_ADMIN_TAGS: list[str | Enum] = ["admin-works"]
_PUBLIC_TAGS: list[str | Enum] = ["works"]


@router.get("/works", tags=_PUBLIC_TAGS)
@inject
async def list_public_works(
    product_slug: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
    use_case: ListPublicWorks = Depends(Provide["works.list_public_works"]),
) -> WorkPageOut:
    query = ListPublicWorksQuery(product_slug=product_slug, limit=limit, offset=offset)
    return WorkPageOut.from_page(await use_case(query))


@router.get("/works/by-product/{product_slug}", tags=_PUBLIC_TAGS)
@inject
async def list_works_by_product(
    product_slug: str,
    limit: Annotated[int, Query(ge=1, le=12)] = 12,
    use_case: ListWorksByProduct = Depends(Provide["works.list_works_by_product"]),
) -> list[WorkOut]:
    works = await use_case(ListWorksByProductQuery(product_slug=product_slug, limit=limit))
    return [WorkOut.from_dto(work) for work in works]


@router.get(_ADMIN, responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def list_admin_works(
    q: Annotated[str | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
    product_id: Annotated[uuid.UUID | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ListAdminWorks = Depends(Provide["works.list_admin_works"]),
) -> WorkPageOut:
    query = ListAdminWorksQuery(
        q=q,
        is_active=is_active,
        product_id=product_id,
        limit=limit,
        offset=offset,
        auth_token=authorization,
    )
    return WorkPageOut.from_page(await use_case(query))


@router.post(_ADMIN, status_code=status.HTTP_201_CREATED, responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def create_work(
    body: WorkCreateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: CreateWork = Depends(Provide["works.create_work"]),
) -> WorkOut:
    return WorkOut.from_dto(await use_case(body.to_command(authorization)))


@router.get(_ADMIN + "/{work_id}", responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def get_admin_work(
    work_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: GetAdminWork = Depends(Provide["works.get_admin_work"]),
) -> WorkOut:
    return WorkOut.from_dto(
        await use_case(WorkIdCommand(work_id=work_id, auth_token=authorization))
    )


@router.patch(_ADMIN + "/{work_id}", responses=_ERRORS, tags=_ADMIN_TAGS)
@inject
async def update_work(
    work_id: uuid.UUID,
    body: WorkUpdateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: UpdateWork = Depends(Provide["works.update_work"]),
) -> WorkOut:
    return WorkOut.from_dto(await use_case(body.to_command(work_id, authorization)))


@router.delete(
    _ADMIN + "/{work_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRORS,
    tags=_ADMIN_TAGS,
)
@inject
async def delete_work(
    work_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: DeleteWork = Depends(Provide["works.delete_work"]),
) -> None:
    await use_case(WorkIdCommand(work_id=work_id, auth_token=authorization))

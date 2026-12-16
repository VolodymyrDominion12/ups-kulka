"""Integrations & social publishing HTTP adapter (thin, see backend/AGENTS.md)."""

import uuid
from enum import Enum
from typing import Annotated, Any

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Header, Query, status

from ups_kulka.modules.integrations.application.dto import (
    IntegrationIdCommand,
    ListIntegrationsQuery,
    ListSocialPublicationsQuery,
    RetrySocialPublicationCommand,
)
from ups_kulka.modules.integrations.application.use_cases.manage_integrations import (
    CreateIntegration,
    DeleteIntegration,
    GetIntegration,
    ListIntegrations,
    TestIntegration,
    UpdateIntegration,
)
from ups_kulka.modules.integrations.application.use_cases.publish_social import (
    ListSocialPublications,
    PublishToSocials,
    RetrySocialPublication,
)
from ups_kulka.modules.integrations.presentation.schemas import (
    IntegrationCreateIn,
    IntegrationOut,
    IntegrationTestOut,
    IntegrationUpdateIn,
    SocialPublicationOut,
    SocialPublicationPageOut,
    SocialPublishBatchOut,
    SocialPublishIn,
)
from ups_kulka.shared.application.pagination import DEFAULT_LIMIT, MAX_LIMIT
from ups_kulka.shared.presentation.errors import ErrorOut

router = APIRouter(prefix="/api/v1")

_ERRORS: dict[int | str, dict[str, Any]] = {
    401: {"model": ErrorOut},
    404: {"model": ErrorOut},
    422: {"model": ErrorOut},
}
_INTEGRATIONS = "/admin/integrations"
_PUBLICATIONS = "/admin/social-publications"
_TAGS: list[str | Enum] = ["admin-integrations"]


@router.get(_INTEGRATIONS, responses=_ERRORS, tags=_TAGS)
@inject
async def list_integrations(
    is_enabled: Annotated[bool | None, Query()] = None,
    provider: Annotated[str | None, Query()] = None,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ListIntegrations = Depends(Provide["integrations.list_integrations"]),
) -> list[IntegrationOut]:
    query = ListIntegrationsQuery(
        is_enabled=is_enabled, provider=provider, auth_token=authorization
    )
    items = await use_case(query)
    return [IntegrationOut.from_dto(item) for item in items]


@router.post(_INTEGRATIONS, status_code=status.HTTP_201_CREATED, responses=_ERRORS, tags=_TAGS)
@inject
async def create_integration(
    body: IntegrationCreateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: CreateIntegration = Depends(Provide["integrations.create_integration"]),
) -> IntegrationOut:
    return IntegrationOut.from_dto(await use_case(body.to_command(authorization)))


@router.get(_INTEGRATIONS + "/{integration_id}", responses=_ERRORS, tags=_TAGS)
@inject
async def get_integration(
    integration_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: GetIntegration = Depends(Provide["integrations.get_integration"]),
) -> IntegrationOut:
    cmd = IntegrationIdCommand(integration_id=integration_id, auth_token=authorization)
    return IntegrationOut.from_dto(await use_case(cmd))


@router.patch(_INTEGRATIONS + "/{integration_id}", responses=_ERRORS, tags=_TAGS)
@inject
async def update_integration(
    integration_id: uuid.UUID,
    body: IntegrationUpdateIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: UpdateIntegration = Depends(Provide["integrations.update_integration"]),
) -> IntegrationOut:
    return IntegrationOut.from_dto(await use_case(body.to_command(integration_id, authorization)))


@router.delete(
    _INTEGRATIONS + "/{integration_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=_ERRORS,
    tags=_TAGS,
)
@inject
async def delete_integration(
    integration_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: DeleteIntegration = Depends(Provide["integrations.delete_integration"]),
) -> None:
    await use_case(IntegrationIdCommand(integration_id=integration_id, auth_token=authorization))


@router.post(_INTEGRATIONS + "/{integration_id}/test", responses=_ERRORS, tags=_TAGS)
@inject
async def check_integration_connection(
    integration_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: TestIntegration = Depends(Provide["integrations.test_integration"]),
) -> IntegrationTestOut:
    cmd = IntegrationIdCommand(integration_id=integration_id, auth_token=authorization)
    return IntegrationTestOut.from_dto(await use_case(cmd))


@router.post(_PUBLICATIONS, responses=_ERRORS, tags=_TAGS)
@inject
async def publish_to_socials(
    body: SocialPublishIn,
    authorization: Annotated[str | None, Header()] = None,
    use_case: PublishToSocials = Depends(Provide["integrations.publish_to_socials"]),
) -> SocialPublishBatchOut:
    return SocialPublishBatchOut.from_dto(await use_case(body.to_command(authorization)))


@router.get(_PUBLICATIONS, responses=_ERRORS, tags=_TAGS)
@inject
async def list_social_publications(
    source_type: Annotated[str | None, Query()] = None,
    source_id: Annotated[uuid.UUID | None, Query()] = None,
    integration_id: Annotated[uuid.UUID | None, Query()] = None,
    pub_status: Annotated[str | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
    authorization: Annotated[str | None, Header()] = None,
    use_case: ListSocialPublications = Depends(Provide["integrations.list_social_publications"]),
) -> SocialPublicationPageOut:
    query = ListSocialPublicationsQuery(
        source_type=source_type,
        source_id=source_id,
        integration_id=integration_id,
        status=pub_status,
        limit=limit,
        offset=offset,
        auth_token=authorization,
    )
    return SocialPublicationPageOut.from_page(await use_case(query))


@router.post(_PUBLICATIONS + "/{publication_id}/retry", responses=_ERRORS, tags=_TAGS)
@inject
async def retry_social_publication(
    publication_id: uuid.UUID,
    authorization: Annotated[str | None, Header()] = None,
    use_case: RetrySocialPublication = Depends(Provide["integrations.retry_social_publication"]),
) -> SocialPublicationOut:
    cmd = RetrySocialPublicationCommand(publication_id=publication_id, auth_token=authorization)
    return SocialPublicationOut.from_dto(await use_case(cmd))

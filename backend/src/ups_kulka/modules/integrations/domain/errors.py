from ups_kulka.shared.domain.errors import NotFoundError, ValidationError


class InvalidIntegration(ValidationError):
    code = "invalid_integration"


class IntegrationNotFound(NotFoundError):
    code = "integration_not_found"

    def __init__(self, integration_id: str) -> None:
        super().__init__(f"Інтеграцію '{integration_id}' не знайдено")


class PublicationNotFound(NotFoundError):
    code = "publication_not_found"

    def __init__(self, publication_id: str) -> None:
        super().__init__(f"Запис публікації '{publication_id}' не знайдено")


class PublicationSourceNotFound(NotFoundError):
    code = "publication_source_not_found"

    def __init__(self, source_type: str, source_id: str) -> None:
        super().__init__(f"Джерело публікації ({source_type}:{source_id}) не знайдено")


class InvalidPublicationRequest(ValidationError):
    code = "invalid_publication_request"

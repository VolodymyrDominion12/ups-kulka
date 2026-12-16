from ups_kulka.shared.domain.errors import NotFoundError, ValidationError


class InvalidWork(ValidationError):
    code = "invalid_work"


class WorkNotFound(NotFoundError):
    code = "work_not_found"

    def __init__(self, work_id: str) -> None:
        super().__init__(f"Роботу '{work_id}' не знайдено")


class UnknownWorkMedia(ValidationError):
    code = "unknown_media_assets"

    def __init__(self, missing_ids: list[str]) -> None:
        super().__init__(f"Невідомі медіа-файли: {', '.join(missing_ids)}")


class UnknownWorkProducts(ValidationError):
    code = "unknown_products"

    def __init__(self, missing_ids: list[str]) -> None:
        super().__init__(f"Невідомі товари: {', '.join(missing_ids)}")

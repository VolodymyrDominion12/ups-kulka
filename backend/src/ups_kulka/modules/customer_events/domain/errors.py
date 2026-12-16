from ups_kulka.shared.domain.errors import NotFoundError, ValidationError


class CustomerEventNotFound(NotFoundError):
    code = "customer_event_not_found"

    def __init__(self) -> None:
        super().__init__("Свято не знайдено")


class InvalidCustomerEvent(ValidationError):
    code = "invalid_customer_event"


class ConsentRequired(ValidationError):
    code = "consent_required"

    def __init__(self) -> None:
        super().__init__(
            "Підтвердіть, що клієнт погодився на збереження імені та дати народження дитини"
        )


class InvalidEventAction(ValidationError):
    code = "invalid_event_action"

    def __init__(self) -> None:
        super().__init__("Невідома дія: оберіть «Звʼязалися», «Замовили», «Пропустити» або «Нове»")


class InvalidReminderDays(ValidationError):
    code = "invalid_reminder_days"

    def __init__(self) -> None:
        super().__init__("Нагадування можна поставити за 3, 7, 14 або 30 днів")

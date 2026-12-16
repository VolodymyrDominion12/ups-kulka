"""Ukrainian phone number shared by every module that stores customer contacts."""

import re
from dataclasses import dataclass

from ups_kulka.shared.domain.errors import ValidationError

_NON_DIGITS = re.compile(r"\D")


class InvalidPhone(ValidationError):
    code = "invalid_phone"

    def __init__(self) -> None:
        super().__init__("Вкажіть номер у форматі 093 123 45 67 або +380931234567")


@dataclass(frozen=True, slots=True)
class PhoneNumber:
    """Ukrainian mobile/landline number stored as +380XXXXXXXXX."""

    value: str

    @classmethod
    def parse(cls, raw: str) -> "PhoneNumber":
        digits = _NON_DIGITS.sub("", raw)
        if len(digits) == 10 and digits.startswith("0"):
            digits = "38" + digits
        if len(digits) != 12 or not digits.startswith("380"):
            raise InvalidPhone
        return cls("+" + digits)

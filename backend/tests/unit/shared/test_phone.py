import pytest

from ups_kulka.modules.orders.domain.entities import PhoneNumber as OrdersPhoneNumber
from ups_kulka.modules.orders.domain.errors import InvalidPhone as OrdersInvalidPhone
from ups_kulka.shared.domain.phone import InvalidPhone, PhoneNumber


@pytest.mark.parametrize("raw", ["093 111 22 33", "0931112233", "+380931112233"])
def test_phone_is_normalized(raw: str) -> None:
    assert PhoneNumber.parse(raw).value == "+380931112233"


def test_bad_phone_has_shared_error_code() -> None:
    with pytest.raises(InvalidPhone) as error:
        PhoneNumber.parse("12345")
    assert error.value.code == "invalid_phone"


def test_orders_reexports_the_shared_phone() -> None:
    assert OrdersPhoneNumber is PhoneNumber
    assert OrdersInvalidPhone is InvalidPhone

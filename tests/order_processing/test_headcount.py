from datetime import date

import pytest
from pydantic import ValidationError

from app.models.order import (
    CateringOrder,
    CustomerDetails,
    DeliveryDetails,
    PackageType,
)


def create_order(**overrides):
    data = {
        "customer": CustomerDetails(phone="91234567"),
        "package": PackageType.SUPER_VALUE,
        "delivery": DeliveryDetails(
            date=date(2027, 1, 15),
            address="123 Example Road",
            postal_code="123456",
            unit_number="#01-01",
        ),
    }

    data.update(overrides)

    return CateringOrder(**data)


def test_headcount_defaults_to_one():
    order = create_order()

    assert order.headcount == 1


def test_supplied_headcount_is_accepted():
    order = create_order(headcount=25)

    assert order.headcount == 25


@pytest.mark.parametrize("headcount", [0, -1, -10])
def test_invalid_headcount_is_rejected(headcount):
    with pytest.raises(ValidationError):
        create_order(headcount=headcount)

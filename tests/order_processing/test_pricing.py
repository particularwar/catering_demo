from decimal import Decimal

import pytest

from app.models.order import PackageType
from app.services.order_processing.pricing import calculate_subtotal


@pytest.mark.parametrize(
    ("package_type", "headcount", "expected"),
    [
        (PackageType.SUPER_VALUE, 1, Decimal("16.00")),
        (PackageType.SUPER_VALUE, 10, Decimal("160.00")),
        (PackageType.HEALTHIER_CHOICE, 20, Decimal("376.00")),
        (PackageType.NASI_LEMAK, 30, Decimal("660.00")),
    ],
)
def test_calculate_subtotal(package_type, headcount, expected):
    assert calculate_subtotal(package_type, headcount) == expected


def test_default_headcount_is_one():
    assert calculate_subtotal(
        PackageType.SUPER_VALUE
    ) == Decimal("16.00")


@pytest.mark.parametrize("headcount", [0, -1, -10])
def test_invalid_headcount_is_rejected(headcount):
    with pytest.raises(ValueError):
        calculate_subtotal(PackageType.SUPER_VALUE, headcount)


@pytest.mark.parametrize("headcount", [1.5, "10", True])
def test_non_integer_headcount_is_rejected(headcount):
    with pytest.raises(ValueError):
        calculate_subtotal(PackageType.SUPER_VALUE, headcount)

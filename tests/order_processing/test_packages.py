import pytest

from app.models.order import PackageType
from app.services.order_processing.packages import (
    CFK_PACKAGES,
    get_package,
)


def test_all_cfk_packages_exist():
    assert len(CFK_PACKAGES) == 3


@pytest.mark.parametrize(
    ("package_type", "expected_price"),
    [
        (PackageType.SUPER_VALUE, 16.00),
        (PackageType.HEALTHIER_CHOICE, 18.80),
        (PackageType.NASI_LEMAK, 22.00),
    ],
)
def test_package_prices(package_type, expected_price):
    package = get_package(package_type)

    assert package.price_per_person == expected_price


def test_unknown_package_raises_error():
    with pytest.raises(ValueError):
        get_package("Unknown Package")

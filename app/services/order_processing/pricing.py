from decimal import Decimal

from app.models.order import PackageType
from app.services.order_processing.packages import get_package


def calculate_subtotal(
    package_type: PackageType,
    headcount: int = 1,
) -> Decimal:
    if isinstance(headcount, bool) or not isinstance(headcount, int):
        raise ValueError("Headcount must be a whole number.")

    if headcount <= 0:
        raise ValueError("Headcount must be greater than zero.")

    package = get_package(package_type)

    price_per_person = Decimal(str(package.price_per_person))

    return price_per_person * headcount


from dataclasses import dataclass

from app.models.order import PackageType


@dataclass(frozen=True)
class CateringPackage:
    package_type: PackageType
    price_per_person: float
    description: str = ""


CFK_PACKAGES = {
    PackageType.SUPER_VALUE: CateringPackage(
        package_type=PackageType.SUPER_VALUE,
        price_per_person=16.00,
    ),
    PackageType.HEALTHIER_CHOICE: CateringPackage(
        package_type=PackageType.HEALTHIER_CHOICE,
        price_per_person=18.80,
    ),
    PackageType.NASI_LEMAK: CateringPackage(
        package_type=PackageType.NASI_LEMAK,
        price_per_person=22.00,
    ),
}


def get_package(
    package_type: PackageType,
    packages: dict[PackageType, CateringPackage] = CFK_PACKAGES,
) -> CateringPackage:
    try:
        return packages[package_type]
    except KeyError:
        raise ValueError(f"Unknown catering package: {package_type}")

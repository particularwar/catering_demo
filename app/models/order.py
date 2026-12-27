from datetime import date
from enum import Enum

from pydantic import BaseModel, Field


class PackageType(str, Enum):
    SUPER_VALUE = "Super Value Buffet"
    HEALTHIER_CHOICE = "Healthier Choice Menu"
    NASI_LEMAK = "Special Nasi Lemak Buffet"


class CustomerDetails(BaseModel):
    name: str | None = None
    phone: str


class AddressDetails(BaseModel):
    # General address fields sourced from OneMap
    postal_code: str
    block_number: str | None = None
    road_name: str | None = None
    building_name: str | None = None
    full_address: str | None = None

    # Additional details supplied by the customer
    unit_number: str | None = None
    additional_details: dict[str, str] = Field(default_factory=dict)


class DeliveryDetails(BaseModel):
    date: date
    address: AddressDetails


class CateringOrder(BaseModel):
    customer: CustomerDetails
    package: PackageType
    headcount: int = Field(default=1, gt=0)
    delivery: DeliveryDetails

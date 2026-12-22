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


class DeliveryDetails(BaseModel):
    date: date
    address: str
    postal_code: str
    unit_number: str


class CateringOrder(BaseModel):
    customer: CustomerDetails
    package: PackageType
    headcount: int = Field(default=1, gt=0)
    delivery: DeliveryDetails
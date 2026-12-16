from app.models.order import (
    CateringOrder,
    CustomerDetails,
    DeliveryDetails,
    PackageType,
)

order = CateringOrder(
    customer=CustomerDetails(
        name="Test Customer",
        phone="6591234567",
    ),
    package=PackageType.NASI_LEMAK,
    headcount=30,
    delivery=DeliveryDetails(
        date="2026-12-20",
        address="1 Example Street",
        postal_code="123456",
        unit_number="#01-01",
    ),
)

print(order.model_dump())
from app.models.order import (
    AddressDetails,
    CateringOrder,
    CustomerDetails,
    DeliveryDetails,
    PackageType,
)


def test_catering_order_uses_structured_address():
    order = CateringOrder(
        customer=CustomerDetails(
            name="Test Customer",
            phone="6591234567",
        ),
        package=PackageType.NASI_LEMAK,
        headcount=30,
        delivery=DeliveryDetails(
            date="2026-12-20",
            address=AddressDetails(
                postal_code="123456",
                block_number="1",
                road_name="Example Street",
                building_name="Example Building",
                full_address="1 Example Street",
                unit_number="#01-01",
                additional_details={
                    "delivery_instruction": "Use side entrance",
                },
            ),
        ),
    )

    address = order.delivery.address

    assert address.postal_code == "123456"
    assert address.block_number == "1"
    assert address.road_name == "Example Street"
    assert address.building_name == "Example Building"
    assert address.unit_number == "#01-01"
    assert address.additional_details == {
        "delivery_instruction": "Use side entrance",
    }

    dumped = order.model_dump()
    assert dumped["delivery"]["address"]["postal_code"] == "123456"
    assert dumped["delivery"]["address"]["unit_number"] == "#01-01"

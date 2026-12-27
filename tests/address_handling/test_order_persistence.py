from datetime import date

import pytest

from app import database
from app.models.order import (
    AddressDetails,
    CateringOrder,
    CustomerDetails,
    DeliveryDetails,
    PackageType,
)


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    database.initialize_database()


def create_order(address):
    return CateringOrder(
        customer=CustomerDetails(
            name="Test Customer",
            phone="91234567",
        ),
        package=PackageType.SUPER_VALUE,
        headcount=20,
        delivery=DeliveryDetails(
            date=date(2027, 1, 15),
            address=address,
        ),
    )


def test_save_and_retrieve_complete_order(temporary_database):
    address = AddressDetails(
        postal_code="123456",
        block_number="123",
        road_name="EXAMPLE ROAD",
        building_name="EXAMPLE BUILDING",
        full_address="123 EXAMPLE ROAD EXAMPLE BUILDING SINGAPORE 123456",
        unit_number="#05-01",
        additional_details={
            "delivery_instruction": "Use side entrance",
            "landmark": "Next to the coffee shop",
        },
    )
    order = create_order(address)

    database.save_order("ORDER001", order)
    retrieved = database.get_order("ORDER001")

    assert retrieved == order
    assert retrieved.delivery.address.postal_code == "123456"
    assert retrieved.delivery.address.block_number == "123"
    assert retrieved.delivery.address.road_name == "EXAMPLE ROAD"
    assert retrieved.delivery.address.building_name == "EXAMPLE BUILDING"
    assert retrieved.delivery.address.unit_number == "#05-01"
    assert retrieved.delivery.address.additional_details == {
        "delivery_instruction": "Use side entrance",
        "landmark": "Next to the coffee shop",
    }


def test_save_and_retrieve_address_with_missing_optional_fields(
    temporary_database,
):
    address = AddressDetails(
        postal_code="654321",
        block_number="456",
    )
    order = create_order(address)

    database.save_order("ORDER002", order)
    retrieved = database.get_order("ORDER002")

    assert retrieved == order
    assert retrieved.delivery.address.postal_code == "654321"
    assert retrieved.delivery.address.block_number == "456"
    assert retrieved.delivery.address.road_name is None
    assert retrieved.delivery.address.building_name is None
    assert retrieved.delivery.address.full_address is None
    assert retrieved.delivery.address.unit_number is None
    assert retrieved.delivery.address.additional_details == {}


def test_retrieve_nonexistent_order_returns_none(temporary_database):
    assert database.get_order("DOES_NOT_EXIST") is None


def test_saving_existing_order_updates_it(temporary_database):
    first_order = create_order(
        AddressDetails(
            postal_code="123456",
            block_number="123",
        )
    )
    updated_order = create_order(
        AddressDetails(
            postal_code="654321",
            block_number="456",
            road_name="UPDATED ROAD",
            unit_number="#02-03",
        )
    )

    database.save_order("ORDER003", first_order)
    database.save_order("ORDER003", updated_order)

    retrieved = database.get_order("ORDER003")

    assert retrieved == updated_order

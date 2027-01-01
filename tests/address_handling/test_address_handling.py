
import pytest

from app.models.order import AddressDetails
from app.services.address_handling import address_handling


@pytest.fixture
def onemap_address():
    return AddressDetails(
        postal_code="123456",
        block_number="123",
        road_name="EXAMPLE ROAD",
        building_name="EXAMPLE BUILDING",
        full_address=(
            "123 EXAMPLE ROAD EXAMPLE BUILDING SINGAPORE 123456"
        ),
    )


@pytest.mark.asyncio
async def test_silent_customer_uses_onemap(monkeypatch, onemap_address):
    async def fake_lookup(postal_code):
        assert postal_code == "123456"
        return onemap_address

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address("123456")

    assert isinstance(address, AddressDetails)
    assert address.postal_code == "123456"
    assert address.block_number == "123"
    assert address.road_name == "EXAMPLE ROAD"
    assert address.building_name == "EXAMPLE BUILDING"
    assert address.unit_number is None
    assert address.additional_details == {}


@pytest.mark.asyncio
async def test_onemap_takes_precedence_over_customer_details(
    monkeypatch, onemap_address
):
    async def fake_lookup(postal_code):
        return onemap_address

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address(
        "123456",
        block_number="999",
        road_name="CUSTOMER ROAD",
        building_name="CUSTOMER BUILDING",
        full_address="CUSTOMER ADDRESS",
    )

    assert address.block_number == "123"
    assert address.road_name == "EXAMPLE ROAD"
    assert address.building_name == "EXAMPLE BUILDING"
    assert address.full_address == onemap_address.full_address


@pytest.mark.asyncio
async def test_customer_details_fill_missing_onemap_fields(monkeypatch):
    async def fake_lookup(postal_code):
        return AddressDetails(
            postal_code="123456",
            block_number="123",
        )

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address(
        "123456",
        road_name="CUSTOMER ROAD",
        building_name="CUSTOMER BUILDING",
        full_address="CUSTOMER ADDRESS",
    )

    assert address.block_number == "123"
    assert address.road_name == "CUSTOMER ROAD"
    assert address.building_name == "CUSTOMER BUILDING"
    assert address.full_address == "CUSTOMER ADDRESS"


@pytest.mark.asyncio
async def test_customer_additional_details_are_preserved(
    monkeypatch, onemap_address
):
    async def fake_lookup(postal_code):
        return onemap_address

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address(
        "123456",
        unit_number="#05-01",
        additional_details={
            "delivery_instruction": "Use side entrance",
            "landmark": "Next to the coffee shop",
        },
    )

    assert address.unit_number == "#05-01"
    assert address.additional_details == {
        "delivery_instruction": "Use side entrance",
        "landmark": "Next to the coffee shop",
    }


@pytest.mark.asyncio
async def test_onemap_returned_postal_code_is_used(monkeypatch):
    async def fake_lookup(postal_code):
        return AddressDetails(
            postal_code="123456",
            block_number="123",
        )

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address("123456")

    assert address.postal_code == "123456"


@pytest.mark.asyncio
async def test_no_onemap_match_returns_none(monkeypatch):
    async def fake_lookup(postal_code):
        return None

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address("123456")

    assert address is None


@pytest.mark.asyncio
async def test_no_general_address_details_returns_none(monkeypatch):
    async def fake_lookup(postal_code):
        return AddressDetails(postal_code="123456")

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    address = await address_handling.resolve_address(
        "123456",
        unit_number="#05-01",
        additional_details={"landmark": "Near the coffee shop"},
    )

    assert address is None


@pytest.mark.asyncio
async def test_lookup_errors_propagate(monkeypatch):
    async def fake_lookup(postal_code):
        raise ValueError("Invalid postal code")

    monkeypatch.setattr(address_handling, "lookup_address", fake_lookup)

    with pytest.raises(ValueError, match="Invalid postal code"):
        await address_handling.resolve_address("invalid")


import pytest

from app.models.order import AddressDetails
from app.services.address_handling import address_handling, onemap


@pytest.fixture
def onemap_result():
    return {
        "POSTAL": "123456",
        "BLK_NO": "123",
        "ROAD_NAME": "EXAMPLE ROAD",
        "BUILDING": "EXAMPLE BUILDING",
        "ADDRESS": "123 EXAMPLE ROAD EXAMPLE BUILDING SINGAPORE 123456",
    }


@pytest.mark.asyncio
async def test_silent_customer_uses_onemap(monkeypatch, onemap_result):
    async def fake_search(postal_code):
        assert postal_code == "123456"
        return onemap_result

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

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
    monkeypatch, onemap_result
):
    async def fake_search(postal_code):
        return onemap_result

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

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
    assert address.full_address == onemap_result["ADDRESS"]


@pytest.mark.asyncio
async def test_customer_details_fill_missing_onemap_fields(monkeypatch):
    async def fake_search(postal_code):
        return {
            "POSTAL": "123456",
            "BLK_NO": "123",
            "ROAD_NAME": "",
            "BUILDING": "",
            "ADDRESS": "",
        }

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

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
    monkeypatch, onemap_result
):
    async def fake_search(postal_code):
        return onemap_result

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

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
    async def fake_search(postal_code):
        assert postal_code == "123456"
        return {
            "POSTAL": "123456",
            "BLK_NO": "123",
            "ROAD_NAME": "EXAMPLE ROAD",
        }

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

    address = await address_handling.resolve_address("123456")

    assert address.postal_code == "123456"


@pytest.mark.asyncio
async def test_no_onemap_match_returns_none(monkeypatch):
    async def fake_search(postal_code):
        return None

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

    address = await address_handling.resolve_address("123456")

    assert address is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "result",
    [
        {},
        {"POSTAL": "123456"},
        {"POSTAL": None, "BLK_NO": "123"},
        {"POSTAL": "123456", "BLK_NO": "", "ROAD_NAME": "", "BUILDING": "", "ADDRESS": ""},
        [],
        "invalid response",
    ],
)
async def test_unusable_onemap_response_returns_none(monkeypatch, result):
    async def fake_search(postal_code):
        return result

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

    address = await address_handling.resolve_address("123456")

    assert address is None


@pytest.mark.asyncio
async def test_onemap_value_error_propagates(monkeypatch):
    async def fake_search(postal_code):
        raise ValueError("Invalid postal code")

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

    with pytest.raises(ValueError, match="Invalid postal code"):
        await address_handling.resolve_address("invalid")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        onemap.OneMapAuthenticationError("Authentication failed"),
        onemap.OneMapAPIError("API request failed"),
    ],
)
async def test_onemap_errors_propagate(monkeypatch, error):
    async def fake_search(postal_code):
        raise error

    monkeypatch.setattr(address_handling, "search_postal_code", fake_search)

    with pytest.raises(type(error)):
        await address_handling.resolve_address("123456")

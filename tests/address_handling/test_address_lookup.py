import pytest

from app.models.order import AddressDetails
from app.services.address_handling import address_lookup


@pytest.mark.asyncio
async def test_lookup_address_maps_onemap_response(monkeypatch):
    async def mock_search(postal_code):
        assert postal_code == "123456"
        return {
            "POSTAL": "123456",
            "BLK_NO": "10",
            "ROAD_NAME": "TEST ROAD",
            "BUILDING": "TEST BUILDING",
            "ADDRESS": "10 TEST ROAD TEST BUILDING",
        }

    monkeypatch.setattr(
        address_lookup,
        "search_postal_code",
        mock_search,
    )

    result = await address_lookup.lookup_address("123456")

    assert isinstance(result, AddressDetails)
    assert result.model_dump() == {
        "postal_code": "123456",
        "block_number": "10",
        "road_name": "TEST ROAD",
        "building_name": "TEST BUILDING",
        "full_address": "10 TEST ROAD TEST BUILDING",
        "unit_number": None,
        "additional_details": {},
    }


@pytest.mark.asyncio
async def test_lookup_address_allows_missing_optional_fields(monkeypatch):
    async def mock_search(postal_code):
        return {
            "POSTAL": "123456",
            "BLK_NO": "10",
        }

    monkeypatch.setattr(
        address_lookup,
        "search_postal_code",
        mock_search,
    )

    result = await address_lookup.lookup_address("123456")

    assert result is not None
    assert result.block_number == "10"
    assert result.road_name is None
    assert result.building_name is None
    assert result.full_address is None


@pytest.mark.asyncio
async def test_lookup_address_trims_whitespace(monkeypatch):
    async def mock_search(postal_code):
        return {
            "POSTAL": " 123456 ",
            "BLK_NO": " 10 ",
            "ROAD_NAME": " ",
            "BUILDING": "",
            "ADDRESS": " 10 TEST ROAD ",
        }

    monkeypatch.setattr(
        address_lookup,
        "search_postal_code",
        mock_search,
    )

    result = await address_lookup.lookup_address("123456")

    assert result.postal_code == "123456"
    assert result.block_number == "10"
    assert result.road_name is None
    assert result.building_name is None
    assert result.full_address == "10 TEST ROAD"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response",
    [
        None,
        "invalid response",
        [],
        {},
        {"BLK_NO": "10"},
        {"POSTAL": ""},
        {"POSTAL": "   "},
    ],
)
async def test_lookup_address_returns_none_for_unusable_response(
    monkeypatch,
    response,
):
    async def mock_search(postal_code):
        return response

    monkeypatch.setattr(
        address_lookup,
        "search_postal_code",
        mock_search,
    )

    result = await address_lookup.lookup_address("123456")

    assert result is None


@pytest.mark.asyncio
async def test_lookup_address_propagates_exceptions(monkeypatch):
    error = RuntimeError("OneMap failed")

    async def mock_search(postal_code):
        raise error

    monkeypatch.setattr(
        address_lookup,
        "search_postal_code",
        mock_search,
    )

    with pytest.raises(RuntimeError) as exc_info:
        await address_lookup.lookup_address("123456")

    assert exc_info.value is error
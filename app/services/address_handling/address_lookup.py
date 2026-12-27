from app.models.order import AddressDetails
from .onemap import search_postal_code


def _clean(value: str | None) -> str | None:
    """Return a trimmed string, or None for missing/blank values."""
    if not isinstance(value, str):
        return None

    value = value.strip()
    return value or None


async def lookup_address(postal_code: str) -> AddressDetails | None:
    """
    Retrieve general address information from OneMap
    and convert it into the application's AddressDetails model.
    """
    result = await search_postal_code(postal_code)

    if not isinstance(result, dict):
        return None

    resolved_postal = _clean(result.get("POSTAL"))

    if resolved_postal is None:
        return None

    return AddressDetails(
        postal_code=resolved_postal,
        block_number=_clean(result.get("BLK_NO")),
        road_name=_clean(result.get("ROAD_NAME")),
        building_name=_clean(result.get("BUILDING")),
        full_address=_clean(result.get("ADDRESS")),
    )
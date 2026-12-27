from app.models.order import AddressDetails
from .onemap import search_postal_code
# from .address_lookup import lookup_address


def _clean(value: str | None) -> str | None:
    """Return a trimmed string, or None for missing/blank values."""
    if not isinstance(value, str):
        return None

    value = value.strip()
    return value or None


async def resolve_address(
    postal_code: str,
    *,
    block_number: str | None = None,
    road_name: str | None = None,
    building_name: str | None = None,
    full_address: str | None = None,
    unit_number: str | None = None,
    additional_details: dict[str, str] | None = None,
) -> AddressDetails | None:
    """
    Resolve an address using OneMap, retaining customer-supplied
    general address details wherever OneMap has no value.

    OneMap takes precedence for every general address field it returns.
    Customer-supplied additional details are retained separately.
    """
    result = await search_postal_code(postal_code)

    if not isinstance(result, dict):
        return None

    resolved_postal = _clean(result.get("POSTAL"))

    if resolved_postal is None:
        return None

    resolved_block = _clean(result.get("BLK_NO")) or _clean(block_number)
    resolved_road = _clean(result.get("ROAD_NAME")) or _clean(road_name)
    resolved_building = _clean(result.get("BUILDING")) or _clean(
        building_name
    )
    resolved_full_address = _clean(result.get("ADDRESS")) or _clean(
        full_address
    )

    # At least one general address detail must be available.
    if not any(
        (
            resolved_block,
            resolved_road,
            resolved_building,
            resolved_full_address,
        )
    ):
        return None

    return AddressDetails(
        postal_code=resolved_postal,
        block_number=resolved_block,
        road_name=resolved_road,
        building_name=resolved_building,
        full_address=resolved_full_address,
        unit_number=_clean(unit_number),
        additional_details=additional_details or {},
    )

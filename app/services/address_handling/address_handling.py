
from app.models.order import AddressDetails
from .address_lookup import lookup_address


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
    lookup = await lookup_address(postal_code)

    if lookup is None:
        return None

    resolved_block = lookup.block_number or _clean(block_number)
    resolved_road = lookup.road_name or _clean(road_name)
    resolved_building = lookup.building_name or _clean(building_name)
    resolved_full_address = lookup.full_address or _clean(full_address)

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
        postal_code=lookup.postal_code,
        block_number=resolved_block,
        road_name=resolved_road,
        building_name=resolved_building,
        full_address=resolved_full_address,
        unit_number=_clean(unit_number),
        additional_details=additional_details or {},
    )

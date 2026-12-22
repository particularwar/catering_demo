from dataclasses import dataclass
from datetime import date, datetime, timedelta, time

from app.services.business_calendar.business_calendar import (
    get_business_calendar,
)

@dataclass(frozen=True)
class DeliveryConfig:
    client_key: str
    delivery_area: str
    delivery_start: time
    delivery_end: time
    advance_working_days: int
    free_delivery: bool


CFK_DELIVERY_CONFIG = DeliveryConfig(
    client_key="cfk",
    delivery_area="Islandwide Singapore",
    delivery_start=time(17, 0),
    delivery_end=time(19, 0),
    advance_working_days=0,
    free_delivery=True,
)

@dataclass(frozen=True)
class DeliveryValidationResult:
    is_valid: bool
    reason: str
    working_days_before_delivery: int


async def validate_delivery_date(
    order_date: date,
    delivery_date: date,
    config: DeliveryConfig = CFK_DELIVERY_CONFIG,
) -> DeliveryValidationResult:

    if (
        isinstance(order_date, datetime)
        or not isinstance(order_date, date)
        or isinstance(delivery_date, datetime)
        or not isinstance(delivery_date, date)
    ):
        raise ValueError("Order and delivery dates must be date objects.")

    if delivery_date <= order_date:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Delivery date must be after the order date.",
            working_days_before_delivery=0,
        )

    calendar = await get_business_calendar(
        client_key=config.client_key,
        start_date=order_date,
        end_date=delivery_date,
    )

    if not calendar.is_complete:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Business calendar data is incomplete.",
            working_days_before_delivery=0,
        )

    order_date_is_open = calendar.is_open_on(order_date)

    if order_date_is_open is None:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Business calendar data is incomplete.",
            working_days_before_delivery=0,
        )

    if not order_date_is_open:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Orders must be placed on a business working day.",
            working_days_before_delivery=0,
        )

    working_days = 0
    current_date = order_date + timedelta(days=1)

    while current_date < delivery_date:
        is_open = calendar.is_open_on(current_date)

        if is_open is None:
            return DeliveryValidationResult(
                is_valid=False,
                reason="Business calendar data is incomplete.",
                working_days_before_delivery=working_days,
            )

        if is_open:
            working_days += 1

        current_date += timedelta(days=1)

    if working_days < config.advance_working_days:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Insufficient business working days before delivery.",
            working_days_before_delivery=working_days,
        )

    delivery_is_open = calendar.is_open_on(delivery_date)

    if delivery_is_open is None:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Business calendar data is incomplete.",
            working_days_before_delivery=working_days,
        )

    if not delivery_is_open:
        return DeliveryValidationResult(
            is_valid=False,
            reason="Business is closed on the requested delivery date.",
            working_days_before_delivery=working_days,
        )

    return DeliveryValidationResult(
        is_valid=True,
        reason="Delivery date is eligible.",
        working_days_before_delivery=working_days,
    )

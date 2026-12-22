from datetime import time, date, datetime
from unittest.mock import AsyncMock, patch
import pytest

from app.services.order_processing.delivery import (
    CFK_DELIVERY_CONFIG,
    DeliveryConfig,
)
from app.services.order_processing.delivery import (
    validate_delivery_date,
)


def test_cfk_delivery_configuration():
    config = CFK_DELIVERY_CONFIG

    assert config.client_key == "cfk"
    assert config.delivery_area == "Islandwide Singapore"
    assert config.delivery_start == time(17, 0)
    assert config.delivery_end == time(19, 0)
    assert config.advance_working_days == 0
    assert config.free_delivery is True


def test_custom_delivery_configuration():
    config = DeliveryConfig(
        client_key="other_client",
        delivery_area="Central Singapore",
        delivery_start=time(18, 0),
        delivery_end=time(20, 0),
        advance_working_days=2,
        free_delivery=True,
    )

    assert config.advance_working_days == 2
    assert config.delivery_start == time(18, 0)

@pytest.mark.asyncio
async def test_valid_delivery_date():
    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: True,
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),  # Tuesday
            date(2027, 1, 14),  # Thursday
        )

    assert result.is_valid is True
    assert result.working_days_before_delivery == 1


@pytest.mark.asyncio
async def test_next_business_day_delivery_is_eligible():
    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: True,
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),
            date(2027, 1, 13),
        )

    assert result.is_valid is True
    assert result.working_days_before_delivery == 0


@pytest.mark.asyncio
async def test_closed_delivery_date():
    def is_open(day):
        return day != date(2027, 1, 14)

    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: is_open(day),
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),
            date(2027, 1, 14),
        )

    assert result.is_valid is False
    assert "closed" in result.reason.lower()


@pytest.mark.asyncio
async def test_incomplete_calendar_rejected():
    mock_calendar = type(
        "MockCalendar",
        (),
        {"is_complete": False},
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),
            date(2027, 1, 14),
        )

    assert result.is_valid is False
    assert "incomplete" in result.reason.lower()


@pytest.mark.asyncio
async def test_delivery_date_must_be_after_order_date():
    result = await validate_delivery_date(
        date(2027, 1, 12),
        date(2027, 1, 12),
    )

    assert result.is_valid is False

@pytest.mark.asyncio
async def test_next_open_business_day_is_eligible():
    def is_open(day):
        return day != date(2027, 1, 13)  # Wednesday closed

    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: is_open(day),
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),  # Tuesday order
            date(2027, 1, 14),  # Thursday delivery
        )

    assert result.is_valid is True
    assert result.working_days_before_delivery == 0

@pytest.mark.asyncio
async def test_order_placed_on_closed_day_is_rejected():
    def is_open(day):
        return day != date(2027, 1, 12)  # Tuesday closed

    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: is_open(day),
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),  # Tuesday order (closed)
            date(2027, 1, 13),  # Wednesday delivery
        )

    assert result.is_valid is False
    assert "orders must be placed" in result.reason.lower()

@pytest.mark.asyncio
async def test_unknown_order_date_rejected():
    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: None,
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),
            date(2027, 1, 13),
        )

    assert result.is_valid is False
    assert "incomplete" in result.reason.lower()

@pytest.mark.asyncio
async def test_unknown_delivery_date_rejected():
    def is_open(day):
        if day == date(2027, 1, 13):
            return None
        return True

    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: is_open(day),
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),  # Tuesday order
            date(2027, 1, 13),  # Wednesday, unknown status
        )

    assert result.is_valid is False
    assert "incomplete" in result.reason.lower()

@pytest.mark.asyncio
@pytest.mark.parametrize(
    "order_date, delivery_date",
    [
        ("2027-01-12", date(2027, 1, 13)),
        (date(2027, 1, 12), "2027-01-13"),
        (None, date(2027, 1, 13)),
        (date(2027, 1, 12), None),
        (datetime(2027, 1, 12, 10, 0), date(2027, 1, 13)),
        (date(2027, 1, 12), datetime(2027, 1, 13, 10, 0)),
    ],
)
async def test_invalid_date_types_rejected(order_date, delivery_date):
    with pytest.raises(ValueError, match="date objects"):
        await validate_delivery_date(order_date, delivery_date)

@pytest.mark.asyncio
async def test_unknown_intermediate_date_rejected():
    def is_open(day):
        if day == date(2027, 1, 13):
            return None
        return True

    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: is_open(day),
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),  # Tuesday order
            date(2027, 1, 14),  # Thursday delivery
        )

    assert result.is_valid is False
    assert "incomplete" in result.reason.lower()

@pytest.mark.asyncio
async def test_custom_advance_working_days_enforced():
    config = DeliveryConfig(
        client_key="test-client",
        delivery_area="Test area",
        delivery_start=time(17, 0),
        delivery_end=time(19, 0),
        advance_working_days=1,
        free_delivery=True,
    )

    mock_calendar = type(
        "MockCalendar",
        (),
        {
            "is_complete": True,
            "is_open_on": lambda self, day: True,
        },
    )()

    with patch(
        "app.services.order_processing.delivery.get_business_calendar",
        new_callable=AsyncMock,
        return_value=mock_calendar,
    ):
        result = await validate_delivery_date(
            date(2027, 1, 12),
            date(2027, 1, 13),
            config,
        )

    assert result.is_valid is False
    assert "insufficient" in result.reason.lower()
    assert result.working_days_before_delivery == 0


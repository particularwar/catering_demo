from datetime import date
import httpx
import pytest

from app.services.business_calendar.MOM_holidays import (
    CalendarDataError,
    fetch_mom_public_holidays,
)


ENDPOINT = "https://data.gov.sg/api/action/datastore_search"


def make_payload(records, total=None):
    return {
        "success": True,
        "result": {
            "records": records,
            "total": len(records) if total is None else total,
        },
    }


def make_record(date, day, holiday):
    return {
        "date": date,
        "day": day,
        "holiday": holiday,
    }


def make_client(handler):
    return httpx.AsyncClient(
        transport=httpx.MockTransport(handler)
    )


@pytest.mark.asyncio
async def test_duplicate_dates_are_merged():
    records = [
        make_record("2027-01-01", "Friday", "New Year's Day"),
        make_record("2027-01-01", "Friday", "Additional Holiday"),
    ]

    async def handler(request):
        return httpx.Response(
            200,
            json=make_payload(records),
        )

    async with make_client(handler) as client:
        calendar = await fetch_mom_public_holidays(client)

    assert len(calendar.holidays) == 1
    assert calendar.holidays[0].name == (
        "Additional Holiday / New Year's Day"
    )
    assert calendar.holidays[0].source == "mom"


@pytest.mark.asyncio
async def test_incomplete_dataset_raises_error():
    record = make_record(
        "2027-01-01",
        "Friday",
        "New Year's Day",
    )

    async def handler(request):
        offset = int(
            request.url.params.get("offset", "0")
        )

        if offset == 0:
            return httpx.Response(
                200,
                json=make_payload([record], total=2),
            )

        return httpx.Response(
            200,
            json=make_payload([], total=2),
        )

    async with make_client(handler) as client:
        with pytest.raises(
            CalendarDataError,
            match="incomplete page",
        ):
            await fetch_mom_public_holidays(client)


@pytest.mark.asyncio
async def test_invalid_date_raises_error():
    records = [
        make_record(
            "2027-02-30",
            "Tuesday",
            "Invalid Holiday",
        )
    ]

    async def handler(request):
        return httpx.Response(
            200,
            json=make_payload(records),
        )

    async with make_client(handler) as client:
        with pytest.raises(
            CalendarDataError,
            match="Invalid holiday date",
        ):
            await fetch_mom_public_holidays(client)


@pytest.mark.asyncio
async def test_http_500_raises_error():
    async def handler(request):
        return httpx.Response(500)

    async with make_client(handler) as client:
        with pytest.raises(
            CalendarDataError,
            match="HTTP 500",
        ):
            await fetch_mom_public_holidays(client)


@pytest.mark.asyncio
async def test_malformed_json_raises_error():
    async def handler(request):
        return httpx.Response(
            200,
            content=b"not valid json",
            headers={
                "Content-Type": "application/json"
            },
        )

    async with make_client(handler) as client:
        with pytest.raises(
            CalendarDataError,
            match="invalid JSON",
        ):
            await fetch_mom_public_holidays(client)


@pytest.mark.asyncio
async def test_connection_failure_raises_error():
    async def handler(request):
        raise httpx.ConnectError(
            "Simulated connection failure",
            request=request,
        )

    async with make_client(handler) as client:
        with pytest.raises(
            CalendarDataError,
            match="Unable to connect",
        ):
            await fetch_mom_public_holidays(client)

@pytest.mark.asyncio
async def test_weekday_mismatch_raises_error():
    records = [
        make_record(
            "2027-01-01",
            "Thursday",
            "New Year's Day",
        )
    ]

    async def handler(request):
        return httpx.Response(
            200,
            json=make_payload(records),
        )

    async with make_client(handler) as client:
        with pytest.raises(
            CalendarDataError,
            match="Weekday mismatch",
        ):
            await fetch_mom_public_holidays(client)

@pytest.mark.asyncio
async def test_calendar_coverage_out_of_range_raises_error():
    records = [
        make_record(
            "2027-01-01",
            "Friday",
            "New Year's Day",
        )
    ]

    async def handler(request):
        return httpx.Response(
            200,
            json=make_payload(records),
        )

    async with make_client(handler) as client:
        calendar = await fetch_mom_public_holidays(client)

    with pytest.raises(
        CalendarDataError,
        match="Requested range",
    ):
        calendar.require_coverage(
            date(2028, 1, 1),
            date(2028, 1, 1),
        )
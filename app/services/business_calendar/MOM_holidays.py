
from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx

from app.config import settings


class CalendarDataError(Exception):
    """Raised when calendar data cannot be safely retrieved or validated."""


@dataclass(frozen=True)
class NonWorkingDate:
    date: date
    name: str
    source: str


@dataclass(frozen=True)
class MomHolidayCalendar:
    holidays: tuple[NonWorkingDate, ...]
    coverage_start: date
    coverage_end: date

    def require_coverage(
        self,
        start_date: date,
        end_date: date,
    ) -> None:
        if start_date > end_date:
            raise ValueError("Start date must not be after end date.")

        if (
            start_date < self.coverage_start
            or end_date > self.coverage_end
        ):
            raise CalendarDataError(
                f"MOM calendar covers "
                f"{self.coverage_start} to {self.coverage_end}. "
                f"Requested range: {start_date} to {end_date}."
            )


def _normalise_records(
    records: list[dict[str, Any]],
) -> MomHolidayCalendar:

    if not records:
        raise CalendarDataError(
            "MOM returned an empty public-holiday dataset."
        )

    holidays_by_date: dict[date, set[str]] = {}

    for index, record in enumerate(records):

        if not isinstance(record, dict):
            raise CalendarDataError(
                f"Invalid record at index {index}."
            )

        raw_date = record.get("date")
        raw_day = record.get("day")
        raw_holiday = record.get("holiday")

        if not all(
            isinstance(value, str) and value.strip()
            for value in (raw_date, raw_day, raw_holiday)
        ):
            raise CalendarDataError(
                f"Missing or invalid fields in record {index}."
            )

        try:
            holiday_date = date.fromisoformat(raw_date)
        except ValueError as exc:
            raise CalendarDataError(
                f"Invalid holiday date: {raw_date}"
            ) from exc

        if holiday_date.isoformat() != raw_date:
            raise CalendarDataError(
                f"Invalid date format: {raw_date}"
            )

        if raw_day.strip() != holiday_date.strftime("%A"):
            raise CalendarDataError(
                f"Weekday mismatch for {raw_date}: {raw_day}"
            )

        holidays_by_date.setdefault(
            holiday_date, set()
        ).add(raw_holiday.strip())

    holidays = tuple(
        NonWorkingDate(
            date=holiday_date,
            name=" / ".join(sorted(names)),
            source="mom",
        )
        for holiday_date, names in sorted(
            holidays_by_date.items()
        )
    )

    first_date = holidays[0].date
    last_date = holidays[-1].date

    return MomHolidayCalendar(
        holidays=holidays,
        coverage_start=date(first_date.year, 1, 1),
        coverage_end=date(last_date.year, 12, 31),
    )


async def fetch_mom_public_holidays(
    client: httpx.AsyncClient | None = None,
) -> MomHolidayCalendar:
    """
    Retrieve and validate the complete MOM public-holiday dataset.

    An optional HTTPX client can be injected for testing.
    """

    dataset_id = settings.mom_public_holidays_dataset_id
    endpoint = settings.mom_public_holidays_api_url

    if not dataset_id.strip():
        raise CalendarDataError(
            "MOM dataset ID is not configured."
        )

    headers = {}

    if settings.data_gov_sg_api_key:
        headers["x-api-key"] = settings.data_gov_sg_api_key

    owns_client = client is None

    if owns_client:
        client = httpx.AsyncClient(timeout=15.0)

    try:
        offset = 0
        limit = 100
        expected_total = None
        records = []

        while expected_total is None or offset < expected_total:

            try:
                response = await client.get(
                    endpoint,
                    params={
                        "resource_id": dataset_id,
                        "limit": limit,
                        "offset": offset,
                    },
                    headers=headers,
                )

                response.raise_for_status()

                payload = response.json()

            except httpx.HTTPStatusError as exc:
                raise CalendarDataError(
                    f"MOM API returned HTTP "
                    f"{exc.response.status_code}."
                ) from exc

            except httpx.RequestError as exc:
                raise CalendarDataError(
                    f"Unable to connect to MOM API: {exc}"
                ) from exc

            except ValueError as exc:
                raise CalendarDataError(
                    "MOM API returned invalid JSON."
                ) from exc

            if not isinstance(payload, dict):
                raise CalendarDataError(
                    "Invalid MOM API response."
                )

            if payload.get("success") is not True:
                raise CalendarDataError(
                    "MOM API reported an unsuccessful request."
                )

            result = payload.get("result")

            if not isinstance(result, dict):
                raise CalendarDataError(
                    "MOM API response is missing result data."
                )

            page_records = result.get("records")
            total = result.get("total")

            if not isinstance(page_records, list):
                raise CalendarDataError(
                    "MOM API records field is invalid."
                )

            if type(total) is not int or total < 0:
                raise CalendarDataError(
                    "MOM API total field is invalid."
                )

            if expected_total is None:
                expected_total = total

                if expected_total == 0:
                    raise CalendarDataError(
                        "MOM dataset contains no records."
                    )

            elif total != expected_total:
                raise CalendarDataError(
                    "MOM dataset changed during retrieval."
                )

            if not page_records:
                raise CalendarDataError(
                    "MOM API returned an incomplete page."
                )

            records.extend(page_records)
            offset += len(page_records)

            if len(records) > expected_total:
                raise CalendarDataError(
                    "MOM API returned more records than expected."
                )

        if len(records) != expected_total:
            raise CalendarDataError(
                f"Incomplete MOM dataset: "
                f"expected {expected_total}, "
                f"received {len(records)}."
            )

        return _normalise_records(records)

    finally:
        if owns_client:
            await client.aclose()

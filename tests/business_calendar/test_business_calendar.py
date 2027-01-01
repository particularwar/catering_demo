from datetime import date, datetime, timezone
import asyncio
import pytest

from app.services.business_calendar import business_calendar as calendar_module
from app.services.business_calendar.business_calendar import (
    _google_events_to_non_working_dates,
)
from app.services.business_calendar.MOM_holidays import (
    CalendarDataError,
    MomHolidayCalendar,
    NonWorkingDate,
)

def test_all_day_event_creates_closure():
    events = [
        {
            "summary": "Kitchen maintenance",
            "start": {"date": "2027-01-15"},
            "end": {"date": "2027-01-16"},
        }
    ]

    result = _google_events_to_non_working_dates(
        events,
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert len(result) == 1
    assert result[0].date == date(2027, 1, 15)
    assert result[0].name == "Kitchen maintenance"
    assert result[0].source == "google"


def test_multi_day_event_respects_exclusive_end_date():
    events = [
        {
            "summary": "Company holiday",
            "start": {"date": "2027-01-15"},
            "end": {"date": "2027-01-18"},
        }
    ]

    result = _google_events_to_non_working_dates(
        events,
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert [item.date for item in result] == [
        date(2027, 1, 15),
        date(2027, 1, 16),
        date(2027, 1, 17),
    ]


def test_cancelled_and_timed_events_are_ignored():
    events = [
        {
            "summary": "Cancelled closure",
            "status": "cancelled",
            "start": {"date": "2027-01-15"},
            "end": {"date": "2027-01-16"},
        },
        {
            "summary": "Meeting",
            "start": {"dateTime": "2027-01-16T09:00:00+08:00"},
            "end": {"dateTime": "2027-01-16T10:00:00+08:00"},
        },
    ]

    result = _google_events_to_non_working_dates(
        events,
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert result == ()


def test_events_are_clipped_to_requested_date_range():
    events = [
        {
            "summary": "Extended closure",
            "start": {"date": "2027-01-10"},
            "end": {"date": "2027-01-20"},
        }
    ]

    result = _google_events_to_non_working_dates(
        events,
        date(2027, 1, 15),
        date(2027, 1, 17),
    )

    assert [item.date for item in result] == [
        date(2027, 1, 15),
        date(2027, 1, 16),
        date(2027, 1, 17),
    ]


def test_invalid_all_day_event_raises_error():
    events = [
        {
            "summary": "Broken event",
            "start": {"date": "invalid-date"},
            "end": {"date": "2027-01-16"},
        }
    ]

    with pytest.raises(CalendarDataError):
        _google_events_to_non_working_dates(
            events,
            date(2027, 1, 1),
            date(2027, 1, 31),
        )


def test_missing_all_day_date_raises_error():
    events = [
        {
            "summary": "Broken event",
            "start": {},
            "end": {"date": "2027-01-16"},
        }
    ]

    with pytest.raises(CalendarDataError):
        _google_events_to_non_working_dates(
            events,
            date(2027, 1, 1),
            date(2027, 1, 31),
        )

def test_all_sources_succeed(monkeypatch):
    start = date(2027, 1, 1)
    end = date(2027, 1, 31)

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(
                NonWorkingDate(
                    date(2027, 1, 15),
                    "Public Holiday",
                    "mom",
                ),
            ),
            coverage_start=start,
            coverage_end=end,
        )

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )

    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        lambda **kwargs: [],
    )

    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        lambda *args: (),
    )

    result = asyncio.run(
        calendar_module.get_business_calendar(
            "cfk", start, end
        )
    )

    assert result.is_complete is True
    assert result.source_status["mom"].status == "success"
    assert result.source_status["google"].status == "success"
    assert result.source_status["sqlite"].status == "success"
    assert len(result.suggested_closure_dates) == 1


def test_duplicate_closures_are_combined(monkeypatch):
    start = date(2027, 1, 1)
    end = date(2027, 1, 31)
    closure_date = date(2027, 1, 15)

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(
                NonWorkingDate(
                    closure_date, "Public Holiday", "mom"
                ),
            ),
            coverage_start=start,
            coverage_end=end,
        )

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )

    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        lambda **kwargs: [
            {
                "summary": "Kitchen Maintenance",
                "start": {"date": "2027-01-15"},
                "end": {"date": "2027-01-16"},
            }
        ],
    )

    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        lambda *args: (
            NonWorkingDate(
                closure_date, "Weekly Closure", "sqlite"
            ),
        ),
    )

    result = asyncio.run(
        calendar_module.get_business_calendar(
            "cfk", start, end
        )
    )

    assert len(result.non_working_dates) == 1

    closure = result.non_working_dates[0]

    assert closure.date == closure_date
    assert closure.name == (
        "Weekly Closure"
    )
    assert closure.source == "sqlite"

    assert len(result.suggested_closure_dates) == 1

    suggestion = result.suggested_closure_dates[0]
    assert suggestion.date == closure_date
    assert suggestion.name == "Public Holiday / Kitchen Maintenance"
    assert suggestion.source == "mom / google"

    assert len(result.non_working_dates) == 1

    closure = result.non_working_dates[0]
    assert closure.date == closure_date
    assert closure.name == "Weekly Closure"
    assert closure.source == "sqlite"

    assert result.is_open_on(closure_date) is False


def test_google_failure_returns_partial_results(monkeypatch):
    start = date(2027, 1, 1)
    end = date(2027, 1, 31)

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(
                NonWorkingDate(
                    date(2027, 1, 15),
                    "Public Holiday",
                    "mom",
                ),
            ),
            coverage_start=start,
            coverage_end=end,
        )

    def failing_google(**kwargs):
        raise RuntimeError("Google unavailable")

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )

    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        failing_google,
    )

    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        lambda *args: (),
    )

    result = asyncio.run(
        calendar_module.get_business_calendar(
            "cfk", start, end
        )
    )

    assert result.is_complete is False
    assert result.source_status["google"].status == "error"
    assert "Google unavailable" in result.source_status["google"].error
    assert result.source_status["mom"].status == "success"
    assert len(result.suggested_closure_dates) == 1


def test_incomplete_mom_coverage_marks_result_incomplete(monkeypatch):
    start = date(2027, 1, 1)
    end = date(2027, 1, 31)

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(
                NonWorkingDate(
                    date(2027, 1, 15),
                    "Public Holiday",
                    "mom",
                ),
            ),
            coverage_start=date(2027, 1, 10),
            coverage_end=end,
        )

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )

    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        lambda **kwargs: [],
    )

    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        lambda *args: (),
    )

    result = asyncio.run(
        calendar_module.get_business_calendar(
            "cfk", start, end
        )
    )

    assert result.is_complete is False
    assert result.source_status["mom"].status == "incomplete"

    # Available MOM data is still retained.
    assert len(result.suggested_closure_dates) == 1


def test_invalid_date_range_is_rejected():
    with pytest.raises(ValueError):
        asyncio.run(
            calendar_module.get_business_calendar(
                "cfk",
                date(2027, 1, 31),
                date(2027, 1, 1),
            )
        )

def test_business_calendar_confirms_open_date():
    calendar = calendar_module.BusinessCalendar(
        client_key="cfk",
        start_date=date(2027, 1, 1),
        end_date=date(2027, 1, 31),
        non_working_dates=(),
        source_status={
            "mom": calendar_module.CalendarSourceStatus("success"),
            "google": calendar_module.CalendarSourceStatus("success"),
            "sqlite": calendar_module.CalendarSourceStatus("success"),
        },
    )

    assert calendar.is_open_on(date(2027, 1, 15)) is True

def test_business_calendar_confirms_closed_date():
    calendar = calendar_module.BusinessCalendar(
        client_key="cfk",
        start_date=date(2027, 1, 1),
        end_date=date(2027, 1, 31),
        non_working_dates=(
            NonWorkingDate(
                date(2027, 1, 15),
                "Weekly Closure",
                "sqlite",
            ),
        ),
        source_status={
            "mom": calendar_module.CalendarSourceStatus("success"),
            "google": calendar_module.CalendarSourceStatus("error"),
            "sqlite": calendar_module.CalendarSourceStatus("success"),
        },
    )

    assert calendar.is_open_on(date(2027, 1, 15)) is False

def test_mom_suggested_closure_does_not_close_business(monkeypatch):
    start = date(2027, 1, 1)
    end = date(2027, 1, 31)
    holiday_date = date(2027, 1, 15)

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(
                NonWorkingDate(
                    holiday_date,
                    "Public Holiday",
                    "mom",
                ),
            ),
            coverage_start=start,
            coverage_end=end,
        )

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )
    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        lambda **kwargs: [],
    )
    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        lambda *args: (),
    )

    result = asyncio.run(
        calendar_module.get_business_calendar(
            "cfk", start, end
        )
    )

    assert len(result.suggested_closure_dates) == 1
    assert result.suggested_closure_dates[0].source == "mom"
    assert result.non_working_dates == ()
    assert result.is_open_on(holiday_date) is True


def test_google_suggested_closure_does_not_close_business(monkeypatch):
    start = date(2027, 1, 1)
    end = date(2027, 1, 31)

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(),
            coverage_start=start,
            coverage_end=end,
        )

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )

    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        lambda **kwargs: [
            {
                "summary": "Kitchen maintenance",
                "start": {"date": "2027-01-15"},
                "end": {"date": "2027-01-16"},
            }
        ],
    )

    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        lambda *args: (),
    )

    result = asyncio.run(
        calendar_module.get_business_calendar(
            "cfk", start, end
        )
    )

    assert len(result.suggested_closure_dates) == 1
    assert result.suggested_closure_dates[0].source == "google"
    assert result.is_open_on(date(2027, 1, 15)) is True


def test_business_calendar_returns_unknown_when_incomplete():
    calendar = calendar_module.BusinessCalendar(
        client_key="cfk",
        start_date=date(2027, 1, 1),
        end_date=date(2027, 1, 31),
        non_working_dates=(),
        source_status={
            "mom": calendar_module.CalendarSourceStatus("success"),
            "google": calendar_module.CalendarSourceStatus("error"),
            "sqlite": calendar_module.CalendarSourceStatus("success"),
        },
    )

    assert calendar.is_open_on(date(2027, 1, 15)) is None

def test_google_calendar_uses_singapore_timezone(monkeypatch):
    from datetime import date, datetime, timedelta
    from zoneinfo import ZoneInfo

    captured = {}

    async def fake_mom():
        return MomHolidayCalendar(
            holidays=(),
            coverage_start=date(2020, 1, 1),
            coverage_end=date(2027, 12, 31),
        )

    def fake_google(client_key, time_min, time_max, calendar_id="primary"):
        captured["time_min"] = time_min
        captured["time_max"] = time_max
        return []

    def fake_sqlite(client_key, start_date, end_date):
        return ()

    monkeypatch.setattr(
        calendar_module,
        "fetch_mom_public_holidays",
        fake_mom,
    )
    monkeypatch.setattr(
        calendar_module,
        "list_google_calendar_events",
        fake_google,
    )
    monkeypatch.setattr(
        calendar_module,
        "get_sqlite_closures",
        fake_sqlite,
    )

    asyncio.run(
        calendar_module.get_business_calendar(
            client_key="cfk",
            start_date=date(2027, 1, 1),
            end_date=date(2027, 1, 31),
        )
    )

    singapore = ZoneInfo("Asia/Singapore")

    assert captured["time_min"] == "2027-01-01T00:00:00+08:00"
    assert captured["time_max"] == "2027-02-01T00:00:00+08:00"

    def test_google_calendar_timezone_boundaries_represent_correct_utc_instants():
        start = datetime.fromisoformat("2027-01-01T00:00:00+08:00")
        end = datetime.fromisoformat("2027-02-01T00:00:00+08:00")

        assert start.astimezone(timezone.utc) == datetime(
            2026, 12, 31, 16, 0, tzinfo=timezone.utc
        )

        assert end.astimezone(timezone.utc) == datetime(
            2027, 1, 31, 16, 0, tzinfo=timezone.utc
        )
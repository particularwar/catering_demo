from dataclasses import dataclass
from typing import Literal
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.services.business_calendar.MOM_holidays import (
    CalendarDataError,
    NonWorkingDate,
    fetch_mom_public_holidays,
)
from app.services.business_calendar.google_calendar import (
    list_google_calendar_events,
)
from app.services.business_calendar.sqlite_calendar import (
    get_sqlite_closures,
)

CalendarSourceState = Literal["success", "error", "incomplete"]


@dataclass(frozen=True)
class CalendarSourceStatus:
    status: CalendarSourceState
    coverage_start: date | None = None
    coverage_end: date | None = None
    error: str | None = None


@dataclass(frozen=True)
class BusinessCalendar:
    client_key: str
    start_date: date
    end_date: date
    non_working_dates: tuple[NonWorkingDate, ...]
    source_status: dict[str, CalendarSourceStatus]
    suggested_closure_dates: tuple[NonWorkingDate, ...] = ()

    @property
    def is_complete(self) -> bool:
        required_sources = {"mom", "google", "sqlite"}

        return (
            required_sources.issubset(self.source_status)
            and all(
                self.source_status[source].status == "success"
                for source in required_sources
            )
        )

    
    def is_open_on(self, target_date: date) -> bool | None:
        """Determine whether the business is open on a date.

        Returns:
            True: Confirmed open.
            False: Confirmed closed.
            None: Cannot determine because calendar data is incomplete.
        """

        if isinstance(target_date, datetime) or not isinstance(target_date, date):
            raise TypeError("Target date must be a date object.")

        if not self.start_date <= target_date <= self.end_date:
            raise ValueError(
                "Target date is outside the calendar's requested range."
            )

        if any(
            closure.date == target_date
            for closure in self.non_working_dates
        ):
            return False

        if not self.is_complete:
            return None

        return True



def _google_events_to_non_working_dates(
    events: list[dict],
    start_date: date,
    end_date: date,
) -> tuple[NonWorkingDate, ...]:
    """Convert Google all-day events into non-working dates."""

    non_working_dates = []

    for event in events:
        if event.get("status") == "cancelled":
            continue

        event_start = event.get("start", {})
        event_end = event.get("end", {})

        # Ignore timed events.
        if "dateTime" in event_start or "dateTime" in event_end:
            continue

        # Both start and end must contain all-day dates.
        if "date" not in event_start or "date" not in event_end:
            raise CalendarDataError(
                "Google Calendar returned an invalid all-day event."
            )

        try:
            closure_start = date.fromisoformat(event_start["date"])
            closure_end = date.fromisoformat(event_end["date"])
        except (TypeError, ValueError) as exc:
            raise CalendarDataError(
                "Google Calendar returned an invalid event date."
            ) from exc

        if closure_start >= closure_end:
            raise CalendarDataError(
                "Google Calendar returned an invalid event date range."
            )

        # Google Calendar's end date is exclusive.
        current_date = max(closure_start, start_date)
        final_date = min(closure_end - timedelta(days=1), end_date)

        while current_date <= final_date:
            non_working_dates.append(
                NonWorkingDate(
                    date=current_date,
                    name=event.get("summary") or "Google Calendar closure",
                    source="google",
                )
            )

            current_date += timedelta(days=1)

    return tuple(non_working_dates)


async def get_business_calendar(
    client_key: str,
    start_date: date,
    end_date: date,
) -> BusinessCalendar:
    """Retrieve and combine all business calendar sources."""

    if start_date > end_date:
        raise ValueError("Start date must not be after end date.")

    source_status = {}
    suggested_closures = []
    confirmed_closures = []

    # Singapore timezone for Google Calendar boundaries.
    singapore_tz = ZoneInfo("Asia/Singapore")

    time_min = datetime.combine(
        start_date,
        time.min,
        tzinfo=singapore_tz,
    ).isoformat()

    # Google timeMax is exclusive.
    time_max = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=singapore_tz,
    ).isoformat()

    # --------------------------------------------------
    # 1. MOM public holidays
    # --------------------------------------------------

    try:
        mom_calendar = await fetch_mom_public_holidays()

        # Retain any available holidays, even if coverage
        # does not fully cover the requested range.
        mom_closures = tuple(
            holiday
            for holiday in mom_calendar.holidays
            if start_date <= holiday.date <= end_date
        )

        suggested_closures.extend(mom_closures)

        try:
            mom_calendar.require_coverage(start_date, end_date)

            source_status["mom"] = CalendarSourceStatus(
                status="success",
                coverage_start=mom_calendar.coverage_start,
                coverage_end=mom_calendar.coverage_end,
            )

        except CalendarDataError as exc:
            source_status["mom"] = CalendarSourceStatus(
                status="incomplete",
                coverage_start=mom_calendar.coverage_start,
                coverage_end=mom_calendar.coverage_end,
                error=str(exc),
            )

    except Exception as exc:
        source_status["mom"] = CalendarSourceStatus(
            status="error",
            error=str(exc),
        )

    # --------------------------------------------------
    # 2. Google Calendar
    # --------------------------------------------------

    try:
        google_events = list_google_calendar_events(
            client_key=client_key,
            time_min=time_min,
            time_max=time_max,
        )

        google_closures = _google_events_to_non_working_dates(
            google_events,
            start_date,
            end_date,
        )

        suggested_closures.extend(google_closures)

        source_status["google"] = CalendarSourceStatus(
            status="success",
        )

    except Exception as exc:
        source_status["google"] = CalendarSourceStatus(
            status="error",
            error=str(exc),
        )

    # --------------------------------------------------
    # 3. AndersonAI SQLite Calendar
    # --------------------------------------------------

    try:
        sqlite_closures = get_sqlite_closures(
            client_key,
            start_date,
            end_date,
        )

        confirmed_closures.extend(sqlite_closures)

        source_status["sqlite"] = CalendarSourceStatus(
            status="success",
        )

    except Exception as exc:
        source_status["sqlite"] = CalendarSourceStatus(
            status="error",
            error=str(exc),
        )

    # --------------------------------------------------
    # 4. Combine closures by date
    # --------------------------------------------------

    def combine_closures(closures):
        closures_by_date = {}

        for closure in closures:
            if closure.date not in closures_by_date:
                closures_by_date[closure.date] = closure
            else:
                existing = closures_by_date[closure.date]
                closures_by_date[closure.date] = NonWorkingDate(
                    date=closure.date,
                    name=f"{existing.name} / {closure.name}",
                    source=f"{existing.source} / {closure.source}",
                )

        return tuple(closures_by_date.values())


    combined_closures = combine_closures(confirmed_closures)
    combined_suggestions = combine_closures(suggested_closures)

    # --------------------------------------------------
    # 5. Return combined result
    # --------------------------------------------------

    return BusinessCalendar(
        client_key=client_key,
        start_date=start_date,
        end_date=end_date,
        non_working_dates=combined_closures,
        source_status=source_status,
        suggested_closure_dates=combined_suggestions,
    )

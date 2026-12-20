import sqlite3
from datetime import date, datetime, timedelta

from app.database import get_connection
from app.services.business_calendar.MOM_holidays import (
    CalendarDataError,
    NonWorkingDate,
)

def _validate_date(value: date, field_name: str) -> None:
    if isinstance(value, datetime) or not isinstance(value, date):
        raise TypeError(f"{field_name} must be a date object.")

def _validate_client_key(client_key: str) -> None:
    if not isinstance(client_key, str) or not client_key.strip():
        raise ValueError("Client key cannot be empty.")


def _validate_name(name: str) -> None:
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Closure name cannot be empty.")


def _validate_date_range(start_date: date, end_date: date) -> None:
    _validate_date(start_date, "Start date")
    _validate_date(end_date, "End date")

    if start_date > end_date:
        raise ValueError("Start date must not be after end date.")


def add_one_off_closure(
    client_key: str,
    closure_date: date,
    name: str,
) -> None:
    """Store a single closure date for a client."""

    _validate_client_key(client_key)
    _validate_name(name)
    _validate_date(closure_date, "Closure date")

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO business_calendar_closures
                (client_key, closure_date, name)
                VALUES (?, ?, ?)
                """,
                (
                    client_key,
                    closure_date.isoformat(),
                    name.strip(),
                ),
            )

    except sqlite3.Error as exc:
        raise CalendarDataError(
            "Unable to save the SQLite calendar closure."
        ) from exc


def add_weekly_closure_rule(
    client_key: str,
    weekday: int,
    name: str,
    effective_start_date: date,
    effective_end_date: date | None = None,
) -> None:
    """
    Store a recurring weekly closure rule.

    weekday follows Python's weekday convention:
    Monday = 0, Sunday = 6.

    effective_end_date is inclusive.
    None means the rule has no scheduled end date.
    """

    _validate_client_key(client_key)
    _validate_name(name)
    _validate_date(effective_start_date, "Effective start date")

    if effective_end_date is not None:
        _validate_date(effective_end_date, "Effective end date")

    if type(weekday) is not int or not 0 <= weekday <= 6:
        raise ValueError("Weekday must be an integer from 0 to 6.")

    if effective_end_date is not None:
        if effective_start_date > effective_end_date:
            raise ValueError(
                "Effective start date must not be after effective end date."
            )

    try:
        with get_connection() as connection:
            connection.execute(
                """
                INSERT INTO business_calendar_weekly_rules
                (
                    client_key,
                    weekday,
                    name,
                    effective_start_date,
                    effective_end_date
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    client_key,
                    weekday,
                    name.strip(),
                    effective_start_date.isoformat(),
                    (
                        effective_end_date.isoformat()
                        if effective_end_date
                        else None
                    ),
                ),
            )

    except sqlite3.Error as exc:
        raise CalendarDataError(
            "Unable to save the SQLite weekly closure rule."
        ) from exc


def get_sqlite_closures(
    client_key: str,
    start_date: date,
    end_date: date,
) -> tuple[NonWorkingDate, ...]:
    """
    Retrieve one-off and recurring closures for a client
    within an inclusive date range.

    Recurring rules are evaluated against the requested
    range rather than expanded permanently in the database.
    """

    _validate_client_key(client_key)
    _validate_date_range(start_date, end_date)

    closures_by_date: dict[date, set[str]] = {}

    try:
        with get_connection() as connection:

            # Retrieve one-off closures.
            rows = connection.execute(
                """
                SELECT closure_date, name
                FROM business_calendar_closures
                WHERE client_key = ?
                  AND closure_date >= ?
                  AND closure_date <= ?
                """,
                (
                    client_key,
                    start_date.isoformat(),
                    end_date.isoformat(),
                ),
            ).fetchall()

            for row in rows:
                closure_date = date.fromisoformat(
                    row["closure_date"]
                )

                closures_by_date.setdefault(
                    closure_date, set()
                ).add(row["name"])

            # Retrieve recurring rules that overlap the range.
            rules = connection.execute(
                """
                SELECT
                    weekday,
                    name,
                    effective_start_date,
                    effective_end_date
                FROM business_calendar_weekly_rules
                WHERE client_key = ?
                  AND effective_start_date <= ?
                  AND (
                      effective_end_date IS NULL
                      OR effective_end_date >= ?
                  )
                """,
                (
                    client_key,
                    end_date.isoformat(),
                    start_date.isoformat(),
                ),
            ).fetchall()

    except (sqlite3.Error, ValueError) as exc:
        raise CalendarDataError(
            "Unable to retrieve SQLite calendar data."
        ) from exc

    # Evaluate recurring rules within the requested range.
    for rule in rules:
        rule_start = date.fromisoformat(
            rule["effective_start_date"]
        )

        rule_end = (
            date.fromisoformat(rule["effective_end_date"])
            if rule["effective_end_date"]
            else None
        )

        current_date = max(start_date, rule_start)
        final_date = min(end_date, rule_end) if rule_end else end_date

        while current_date <= final_date:
            if current_date.weekday() == rule["weekday"]:
                closures_by_date.setdefault(
                    current_date, set()
                ).add(rule["name"])

            current_date += timedelta(days=1)

    return tuple(
        NonWorkingDate(
            date=closure_date,
            name=" / ".join(sorted(names)),
            source="sqlite",
        )
        for closure_date, names in sorted(
            closures_by_date.items()
        )
    )

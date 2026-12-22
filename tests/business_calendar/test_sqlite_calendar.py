
import sqlite3
from contextlib import contextmanager
from datetime import date

import pytest

from app.services.business_calendar import sqlite_calendar


@pytest.fixture
def test_db(tmp_path, monkeypatch):
    """Provide an isolated SQLite database for each test."""

    db_path = tmp_path / "test_calendar.db"

    @contextmanager
    def test_connection():
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row

        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    with test_connection() as connection:
        connection.execute("""
            CREATE TABLE business_calendar_closures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_key TEXT NOT NULL,
                closure_date TEXT NOT NULL,
                name TEXT NOT NULL,
                UNIQUE(client_key, closure_date, name)
            )
        """)

        connection.execute("""
            CREATE TABLE business_calendar_weekly_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_key TEXT NOT NULL,
                weekday INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),
                name TEXT NOT NULL,
                effective_start_date TEXT NOT NULL,
                effective_end_date TEXT,
                CHECK (
                    effective_end_date IS NULL
                    OR effective_end_date >= effective_start_date
                )
            )
        """)

    monkeypatch.setattr(
        sqlite_calendar,
        "get_connection",
        test_connection,
    )


def test_one_off_closure(test_db):
    sqlite_calendar.add_one_off_closure(
        "cfk",
        date(2027, 1, 15),
        "Kitchen maintenance",
    )

    results = sqlite_calendar.get_sqlite_closures(
        "cfk",
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert len(results) == 1
    assert results[0].date == date(2027, 1, 15)
    assert results[0].name == "Kitchen maintenance"
    assert results[0].source == "sqlite"


def test_weekly_closure_rule(test_db):
    sqlite_calendar.add_weekly_closure_rule(
        "cfk",
        weekday=6,
        name="Sunday closure",
        effective_start_date=date(2027, 1, 1),
        effective_end_date=date(2027, 1, 31),
    )

    results = sqlite_calendar.get_sqlite_closures(
        "cfk",
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert [item.date for item in results] == [
        date(2027, 1, 3),
        date(2027, 1, 10),
        date(2027, 1, 17),
        date(2027, 1, 24),
        date(2027, 1, 31),
    ]


def test_weekly_rule_effective_dates(test_db):
    sqlite_calendar.add_weekly_closure_rule(
        "cfk",
        weekday=6,
        name="Limited Sunday closure",
        effective_start_date=date(2027, 1, 10),
        effective_end_date=date(2027, 1, 24),
    )

    results = sqlite_calendar.get_sqlite_closures(
        "cfk",
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert [item.date for item in results] == [
        date(2027, 1, 10),
        date(2027, 1, 17),
        date(2027, 1, 24),
    ]


def test_client_isolation(test_db):
    sqlite_calendar.add_one_off_closure(
        "cfk",
        date(2027, 1, 15),
        "CFK closure",
    )

    results = sqlite_calendar.get_sqlite_closures(
        "another_client",
        date(2027, 1, 1),
        date(2027, 1, 31),
    )

    assert results == ()


def test_duplicate_closures_on_same_date(test_db):
    sqlite_calendar.add_one_off_closure(
        "cfk",
        date(2027, 1, 15),
        "Kitchen maintenance",
    )

    sqlite_calendar.add_one_off_closure(
        "cfk",
        date(2027, 1, 15),
        "Public holiday",
    )

    results = sqlite_calendar.get_sqlite_closures(
        "cfk",
        date(2027, 1, 15),
        date(2027, 1, 15),
    )

    assert len(results) == 1
    assert results[0].date == date(2027, 1, 15)
    assert results[0].name == (
        "Kitchen maintenance / Public holiday"
    )

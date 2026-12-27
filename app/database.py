import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from app.models.order import CateringOrder

DB_PATH = Path(__file__).resolve().parent.parent / "cfk.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                phone TEXT PRIMARY KEY,
                conversation_data TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                phone TEXT NOT NULL,
                order_data TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS google_oauth_states (
                state TEXT PRIMARY KEY,
                code_verifier TEXT,
                created_at TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS google_calendar_tokens (
                client_key TEXT PRIMARY KEY,
                refresh_token TEXT NOT NULL,
                scopes TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)


        connection.execute("""
            CREATE TABLE IF NOT EXISTS business_calendar_closures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_key TEXT NOT NULL,
                closure_date TEXT NOT NULL,
                name TEXT NOT NULL,
                UNIQUE(client_key, closure_date, name)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS business_calendar_weekly_rules (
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

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_calendar_closures_client_date
            ON business_calendar_closures (client_key, closure_date)
        """)

        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_calendar_rules_client_weekday
            ON business_calendar_weekly_rules (client_key, weekday)
        """)

        columns = {
            row["name"]
            for row in connection.execute(
                "PRAGMA table_info(google_oauth_states)"
            ).fetchall()
        }

        if "code_verifier" not in columns:
            connection.execute("""
                ALTER TABLE google_oauth_states
                ADD COLUMN code_verifier TEXT
            """)

def save_order(order_id: str, order: CateringOrder) -> None:
    """Save or update a catering order."""
    now = datetime.now(timezone.utc).isoformat()
    order_data = json.dumps(order.model_dump(mode="json"))

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO orders (
                order_id,
                phone,
                order_data,
                created_at,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(order_id) DO UPDATE SET
                phone = excluded.phone,
                order_data = excluded.order_data,
                updated_at = excluded.updated_at
            """,
            (
                order_id,
                order.customer.phone,
                order_data,
                now,
                now,
            ),
        )


def get_order(order_id: str) -> CateringOrder | None:
    """Retrieve a saved catering order by its ID."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT order_data
            FROM orders
            WHERE order_id = ?
            """,
            (order_id,),
        ).fetchone()

    if row is None:
        return None

    return CateringOrder.model_validate_json(row["order_data"])


def save_google_oauth_state(state: str, code_verifier: str):
    now = datetime.now(timezone.utc)

    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM google_oauth_states
            WHERE created_at < ?
            """,
            ((now - timedelta(minutes=10)).isoformat(),),
        )

        connection.execute(
            """
            INSERT INTO google_oauth_states
            (state, code_verifier, created_at)
            VALUES (?, ?, ?)
            """,
            (state, code_verifier, now.isoformat()),
        )


def consume_google_oauth_state(state: str) -> str | None:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT code_verifier, created_at
            FROM google_oauth_states
            WHERE state = ?
            """,
            (state,),
        ).fetchone()

        if row is None:
            return None

        connection.execute(
            """
            DELETE FROM google_oauth_states
            WHERE state = ?
            """,
            (state,),
        )

    created_at = datetime.fromisoformat(row["created_at"])
    age = datetime.now(timezone.utc) - created_at

    if not timedelta(0) <= age <= timedelta(minutes=10):
        return None

    return row["code_verifier"]

def save_google_calendar_token(
    client_key: str,
    refresh_token: str,
    scopes: list[str],
):
    if not refresh_token:
        raise ValueError("Refresh token cannot be empty")

    now = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO google_calendar_tokens
            (client_key, refresh_token, scopes, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(client_key) DO UPDATE SET
                refresh_token = excluded.refresh_token,
                scopes = excluded.scopes,
                updated_at = excluded.updated_at
            """,
            (client_key, refresh_token, " ".join(scopes), now),
        )


def get_google_calendar_token(client_key: str):
    with get_connection() as connection:
        return connection.execute(
            """
            SELECT client_key, refresh_token, scopes, updated_at
            FROM google_calendar_tokens
            WHERE client_key = ?
            """,
            (client_key,),
        ).fetchone()

if __name__ == "__main__":
    initialize_database()
    print(f"Database initialized: {DB_PATH}")
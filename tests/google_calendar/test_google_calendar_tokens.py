
from app.database import (
    initialize_database,
    save_google_calendar_token,
    get_google_calendar_token,
)


def test_google_calendar_token_can_be_saved_and_retrieved():
    initialize_database()

    save_google_calendar_token(
        client_key="test_client",
        refresh_token="fake_refresh_token",
        scopes=["calendar.readonly"],
    )

    result = get_google_calendar_token("test_client")

    assert result is not None
    assert result["refresh_token"] == "fake_refresh_token"
    assert result["scopes"] == "calendar.readonly"


def test_google_calendar_token_is_updated():
    save_google_calendar_token(
        client_key="test_client",
        refresh_token="updated_refresh_token",
        scopes=["calendar.readonly"],
    )

    result = get_google_calendar_token("test_client")

    assert result["refresh_token"] == "updated_refresh_token"


def test_unknown_client_has_no_calendar_token():
    assert get_google_calendar_token("unknown_client") is None

from datetime import date, datetime, timezone
from unittest.mock import MagicMock, patch

from app.services.business_calendar.google_calendar import list_google_calendar_events

@patch("app.services.business_calendar.google_calendar.httpx.get")
@patch("app.services.business_calendar.google_calendar.get_google_calendar_credentials")
def test_list_google_calendar_events(
    mock_get_credentials,
    mock_http_get,
):
    mock_credentials = MagicMock()
    mock_credentials.token = "fake_access_token"

    mock_get_credentials.return_value = mock_credentials

    mock_response = MagicMock()
    mock_response.json.return_value = {
        "items": [
            {
                "id": "event123",
                "summary": "CFK Business Closure",
                "start": {"date": "2026-12-25"},
                "end": {"date": "2026-12-26"},
                "status": "confirmed",
            }
        ]
    }

    mock_response.raise_for_status.return_value = None
    mock_http_get.return_value = mock_response

    events = list_google_calendar_events(
        "test_client",
        "2026-12-20T00:00:00+08:00",
        "2026-12-31T23:59:59+08:00",
    )

    assert len(events) == 1
    assert events[0]["summary"] == "CFK Business Closure"

    mock_get_credentials.assert_called_once_with("test_client")
    mock_http_get.assert_called_once()

    request_params = mock_http_get.call_args.kwargs["params"]

    assert request_params["timeMin"] == "2026-12-20T00:00:00+08:00"
    assert request_params["timeMax"] == "2026-12-31T23:59:59+08:00"


@patch("app.services.business_calendar.google_calendar.httpx.get")
@patch("app.services.business_calendar.google_calendar.get_google_calendar_credentials")
def test_list_google_calendar_events_handles_pagination(
    mock_get_credentials,
    mock_http_get,
):
    mock_credentials = MagicMock()
    mock_credentials.token = "fake_access_token"

    mock_get_credentials.return_value = mock_credentials

    first_response = MagicMock()
    first_response.json.return_value = {
        "items": [{"id": "event1"}],
        "nextPageToken": "next_page",
    }
    first_response.raise_for_status.return_value = None

    second_response = MagicMock()
    second_response.json.return_value = {
        "items": [{"id": "event2"}],
    }
    second_response.raise_for_status.return_value = None

    mock_http_get.side_effect = [
        first_response,
        second_response,
    ]

    events = list_google_calendar_events(
        "test_client",
        "2026-12-20T00:00:00+08:00",
        "2026-12-31T23:59:59+08:00",
    )

    assert len(events) == 2
    assert events[0]["id"] == "event1"
    assert events[1]["id"] == "event2"
    assert mock_http_get.call_count == 2

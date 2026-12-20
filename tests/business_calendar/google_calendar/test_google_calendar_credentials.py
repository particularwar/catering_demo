from unittest.mock import MagicMock, patch

import pytest

from app.services.business_calendar.google_calendar import get_google_calendar_credentials

@patch("app.services.business_calendar.google_calendar.Request")
@patch("app.services.business_calendar.google_calendar.Credentials")
@patch("app.services.business_calendar.google_calendar.get_google_calendar_token")
def test_get_google_calendar_credentials(
    mock_get_token,
    mock_credentials,
    mock_request,
):
    mock_get_token.return_value = {
        "client_key": "test_client",
        "refresh_token": "fake_refresh_token",
        "scopes": "https://www.googleapis.com/auth/calendar.readonly",
        "updated_at": "2026-12-20T00:00:00+00:00",
    }

    mock_credential_instance = MagicMock()
    mock_credentials.return_value = mock_credential_instance

    result = get_google_calendar_credentials("test_client")

    mock_credentials.assert_called_once()
    mock_credential_instance.refresh.assert_called_once_with(
        mock_request.return_value
    )
    assert result is mock_credential_instance


@patch("app.services.business_calendar.google_calendar.get_google_calendar_token")
def test_missing_google_calendar_token(mock_get_token):
    mock_get_token.return_value = None

    with pytest.raises(ValueError, match="No Google Calendar credentials found"):
        get_google_calendar_credentials("unknown_client")

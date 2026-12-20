from urllib.parse import parse_qs, urlparse

from app.services.business_calendar.google_calendar import (
    generate_google_authorization_url,
)


def test_google_authorization_url_generation():
    authorization_url, state, code_verifier = generate_google_authorization_url()

    parsed_url = urlparse(authorization_url)
    params = parse_qs(parsed_url.query)

    assert parsed_url.netloc == "accounts.google.com"
    assert parsed_url.path == "/o/oauth2/auth"

    assert params["response_type"] == ["code"]
    assert params["access_type"] == ["offline"]
    assert params["state"] == [state]

    assert state
    assert "calendar.readonly" in params["scope"][0]
    assert code_verifier


def test_google_authorization_url_uses_configured_redirect_uri():
    authorization_url, _, _ = generate_google_authorization_url()

    params = parse_qs(urlparse(authorization_url).query)

    from app.config import settings

    assert params["redirect_uri"] == [settings.google_redirect_uri]

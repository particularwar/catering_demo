from app.config import settings


def test_google_credentials_are_loaded():
    assert settings.google_client_id
    assert settings.google_client_secret
    assert settings.google_redirect_uri == (
        "http://localhost:8000/auth/google/callback"
    )
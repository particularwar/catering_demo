import httpx

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

from app.database import get_google_calendar_token
from app.config import settings


GOOGLE_CALENDAR_SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
]


def create_google_flow(autogenerate_code_verifier=False):
    return Flow.from_client_config(
        {
            "web": {
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.google_redirect_uri],
            }
        },
        scopes=GOOGLE_CALENDAR_SCOPES,
        autogenerate_code_verifier=autogenerate_code_verifier,
    )


def generate_google_authorization_url():
    flow = create_google_flow(
        autogenerate_code_verifier=True
    )

    flow.redirect_uri = settings.google_redirect_uri

    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )

    return authorization_url, state, flow.code_verifier


def exchange_google_authorization_code(code, code_verifier):
    flow = create_google_flow()

    flow.redirect_uri = settings.google_redirect_uri
    flow.code_verifier = code_verifier

    flow.fetch_token(code=code)

    return flow.credentials

def get_google_calendar_credentials(client_key: str):
    token_data = get_google_calendar_token(client_key)

    if token_data is None:
        raise ValueError(
            f"No Google Calendar credentials found for client: {client_key}"
        )

    credentials = Credentials(
        token=None,
        refresh_token=token_data["refresh_token"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        scopes=token_data["scopes"].split(),
    )

    credentials.refresh(Request())

    return credentials


def list_google_calendar_events(
    client_key: str,
    time_min: str,
    time_max: str,
    calendar_id: str = "primary",
):
    credentials = get_google_calendar_credentials(client_key)

    url = (
        "https://www.googleapis.com/calendar/v3/calendars/"
        f"{calendar_id}/events"
    )

    headers = {
        "Authorization": f"Bearer {credentials.token}",
    }

    params = {
        "timeMin": time_min,
        "timeMax": time_max,
        "singleEvents": "true",
        "orderBy": "startTime",
        "maxResults": 2500,
        "fields": "items(id,summary,start,end,status),nextPageToken",
    }

    events = []

    while True:
        response = httpx.get(
            url,
            headers=headers,
            params=params,
            timeout=20,
        )

        response.raise_for_status()

        data = response.json()

        events.extend(data.get("items", []))

        next_page_token = data.get("nextPageToken")

        if not next_page_token:
            break

        params["pageToken"] = next_page_token

    return events

from contextlib import asynccontextmanager
from app.config import settings

from app.services.whatsapp import normalize_incoming_messages
from app.database import (
    initialize_database,
    save_google_oauth_state,
    consume_google_oauth_state,
    save_google_calendar_token,
)
from app.services.business_calendar.google_calendar import (
    generate_google_authorization_url,
    exchange_google_authorization_code,
)

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse, RedirectResponse

from datetime import datetime
from zoneinfo import ZoneInfo

### out of imports zone ###

SINGAPORE_TZ = ZoneInfo("Asia/Singapore")

def get_singapore_now() -> datetime:
    return datetime.now(SINGAPORE_TZ)

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="WhatsApp catering chatbot backend",
    lifespan=lifespan,
)

@app.get("/")
async def root():
    return {"message": f"{settings.app_name} is running!"}


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "environment": settings.environment,
    }

# whatsapp

@app.get("/webhooks/whatsapp")
async def verify_whatsapp_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(
        default=None,
        alias="hub.verify_token",
    ),
    hub_challenge: str | None = Query(
        default=None,
        alias="hub.challenge",
    ),
):
    if hub_mode != "subscribe" or not hub_challenge:
        raise HTTPException(
            status_code=400,
            detail="Invalid webhook verification request",
        )

    if (
        not settings.whatsapp_verify_token
        or hub_verify_token != settings.whatsapp_verify_token
    ):
        raise HTTPException(
            status_code=403,
            detail="Verification token mismatch",
        )

    return PlainTextResponse(content=hub_challenge)

@app.post("/webhooks/whatsapp")
async def receive_whatsapp_webhook(request: Request):
    payload = await request.json()

    messages = normalize_incoming_messages(payload)

    print("\n--- Normalized WhatsApp Messages ---")

    for message in messages:
        print(message)

    print("------------------------------------\n")

    return {
        "status": "received",
        "messages_processed": len(messages),
    }

# google calendar

@app.get("/auth/google")
async def authorize_google_calendar():
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status_code=500,
            detail="Google OAuth credentials are not configured",
        )

    authorization_url, state, code_verifier = (generate_google_authorization_url())
    save_google_oauth_state(state, code_verifier)

    return RedirectResponse(
        url=authorization_url,
        status_code=302,
    )


@app.get("/auth/google/callback")
async def google_calendar_callback(
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    if error:
        raise HTTPException(
            status_code=400,
            detail=f"Google authorization failed: {error}",
        )

    if not code or not state:
        raise HTTPException(
            status_code=400,
            detail="Missing authorization code or state",
        )

    code_verifier = consume_google_oauth_state(state)

    if not code_verifier:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired OAuth state",
        )

    # 1. Exchange the authorization code for credentials
    try:
        credentials = exchange_google_authorization_code(
            code,
            code_verifier,
        )
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Google token exchange failed",
        )

    # 2. Check that Google provided a refresh token
    if not credentials.refresh_token:
        raise HTTPException(
            status_code=400,
            detail="Google did not provide a refresh token",
        )

    # 3. Save the refresh token in SQLite
    save_google_calendar_token(
        client_key=settings.google_calendar_client_key,
        refresh_token=credentials.refresh_token,
        scopes=credentials.scopes or [],
    )

    return {
        "status": "success",
        "message": "Google Calendar credentials saved",
        "client_key": settings.google_calendar_client_key,
        "refresh_token_saved": True,
    }


from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, Request

from app.config import settings
from app.database import initialize_database
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse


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

    print("\n--- WhatsApp Webhook Received ---")
    print(payload)
    print("--------------------------------\n")

    return {"status": "received"}
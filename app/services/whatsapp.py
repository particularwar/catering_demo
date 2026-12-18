import httpx

from app.config import settings
from pathlib import Path

def normalize_incoming_messages(payload: dict) -> list[dict]:
    normalized_messages = []

    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})

            for message in value.get("messages", []):
                message_type = message.get("type")

                message_text = None

                if message_type == "text":
                    message_text = message.get("text", {}).get("body")

                normalized_messages.append({
                    "sender": message.get("from"),
                    "message_id": message.get("id"),
                    "message_type": message_type,
                    "text": message_text,
                })

    return normalized_messages


async def send_whatsapp_text(recipient: str, message: str) -> dict:
    url = (
        f"https://graph.facebook.com/"
        f"{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}/messages"
    )

    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": recipient,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": message,
        },
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            url,
            headers=headers,
            json=payload,
        )

        response.raise_for_status()

        return response.json()


async def send_whatsapp_document(recipient: str, file_path: str | Path) -> dict:
    pdf_path = Path(file_path)

    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    base_url = (
        f"https://graph.facebook.com/"
        f"{settings.whatsapp_api_version}/"
        f"{settings.whatsapp_phone_number_id}"
    )

    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
    }

    async with httpx.AsyncClient(timeout=30.0) as client:

        # Step 1: Upload the PDF to WhatsApp
        with pdf_path.open("rb") as pdf_file:
            upload_response = await client.post(
                f"{base_url}/media",
                headers=headers,
                data={
                    "messaging_product": "whatsapp",
                    "type": "application/pdf",
                },
                files={
                    "file": (
                        pdf_path.name,
                        pdf_file,
                        "application/pdf",
                    ),
                },
            )

        upload_response.raise_for_status()
        upload_data = upload_response.json()

        media_id = upload_data.get("id")

        if not media_id:
            raise RuntimeError(
                f"WhatsApp did not return a media ID: {upload_data}"
            )

        # Step 2: Send the uploaded PDF to the recipient
        message_payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": recipient,
            "type": "document",
            "document": {
                "id": media_id,
                "filename": pdf_path.name,
            },
        }

        send_response = await client.post(
            f"{base_url}/messages",
            headers={
                **headers,
                "Content-Type": "application/json",
            },
            json=message_payload,
        )

        send_response.raise_for_status()

        return send_response.json()

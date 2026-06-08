"""WhatsApp webhook endpoint — receives Twilio messages and responds."""

import base64
import hashlib
import hmac
from html import escape

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.services.whatsapp_service import process_message

router = APIRouter()


@router.post("/webhook")
async def whatsapp_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    Twilio WhatsApp webhook.

    Receives incoming messages, processes them through the chatbot,
    and returns TwiML response.
    """
    form = await request.form()
    if not settings.TWILIO_AUTH_TOKEN:
        raise HTTPException(status_code=503, detail="WhatsApp webhook is not configured")
    signature = request.headers.get("x-twilio-signature", "")
    request_url = (
        f"{settings.PUBLIC_API_URL.rstrip('/')}{request.url.path}"
        if settings.PUBLIC_API_URL
        else str(request.url)
    )
    signed = request_url + "".join(
        f"{key}{form[key]}" for key in sorted(form.keys())
    )
    expected = base64.b64encode(
        hmac.new(
            settings.TWILIO_AUTH_TOKEN.encode(),
            signed.encode(),
            hashlib.sha1,
        ).digest()
    ).decode()
    if not hmac.compare_digest(signature, expected):
        raise HTTPException(status_code=403, detail="Invalid Twilio signature")
    phone = form.get("From", "")
    message = form.get("Body", "")

    response_text = await process_message(db, str(phone), str(message))
    await db.commit()

    # Return TwiML response
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response>"
        f"<Message>{escape(response_text)}</Message>"
        "</Response>"
    )
    return Response(content=twiml, media_type="application/xml")


@router.get("/health")
async def whatsapp_health():
    """Health check for WhatsApp webhook."""
    return {"status": "ok", "service": "whatsapp"}

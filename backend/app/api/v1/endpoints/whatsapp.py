"""WhatsApp webhook endpoint — receives Twilio messages and responds."""

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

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
    phone = form.get("From", "")
    message = form.get("Body", "")

    response_text = await process_message(db, str(phone), str(message))
    await db.commit()

    # Return TwiML response
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response>"
        f"<Message>{response_text}</Message>"
        "</Response>"
    )
    return Response(content=twiml, media_type="application/xml")


@router.get("/health")
async def whatsapp_health():
    """Health check for WhatsApp webhook."""
    return {"status": "ok", "service": "whatsapp"}

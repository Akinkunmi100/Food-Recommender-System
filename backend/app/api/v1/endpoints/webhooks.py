"""Webhooks endpoints for Stripe and Paystack."""

import hashlib
import hmac
import json
import logging
from uuid import UUID

import stripe
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter()

stripe.api_key = settings.STRIPE_SECRET_KEY


async def update_subscription(
    db: AsyncSession,
    user_id: str | None,
    *,
    active: bool,
    plan: str = "free",
    provider: str,
    reference: str | None = None,
) -> None:
    """Apply a verified provider event to a user's subscription state."""
    if not user_id:
        logger.warning("Verified %s event did not include a user_id", provider)
        return
    try:
        parsed_id = UUID(user_id)
    except ValueError:
        logger.warning("Verified %s event included an invalid user_id", provider)
        return
    result = await db.execute(select(User).where(User.id == parsed_id))
    user = result.scalar_one_or_none()
    if not user:
        logger.warning("Verified %s event references an unknown user", provider)
        return
    user.is_premium = active
    user.subscription_plan = plan if active else "free"
    user.subscription_provider = provider
    user.subscription_reference = reference
    user.subscription_status = "active" if active else "cancelled"
    await db.flush()


@router.post("/stripe")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Stripe webhooks."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    if not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(status_code=503, detail="Stripe webhook is not configured")
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError) as exc:
        logger.warning("Rejected invalid Stripe webhook: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid webhook signature") from exc

    event_type = event["type"]
    data = event["data"]["object"]
    metadata = data.get("metadata", {})
    if event_type in {"checkout.session.completed", "customer.subscription.updated"}:
        await update_subscription(
            db,
            metadata.get("user_id"),
            active=True,
            plan=metadata.get("plan", "premium"),
            provider="stripe",
            reference=data.get("subscription") or data.get("id"),
        )
    elif event_type == "customer.subscription.deleted":
        await update_subscription(
            db,
            metadata.get("user_id"),
            active=False,
            provider="stripe",
            reference=data.get("id"),
        )

    return {"status": "success"}


@router.post("/paystack")
async def paystack_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Paystack webhooks."""
    payload = await request.body()
    sig_header = request.headers.get("x-paystack-signature")
    if not settings.PAYSTACK_SECRET_KEY:
        raise HTTPException(status_code=503, detail="Paystack webhook is not configured")
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing signature")

    secret = settings.PAYSTACK_SECRET_KEY.encode("utf-8")
    computed_sig = hmac.new(secret, payload, hashlib.sha512).hexdigest()

    if not hmac.compare_digest(computed_sig, sig_header):
        logger.warning("Rejected invalid Paystack signature")
        raise HTTPException(status_code=400, detail="Invalid signature")

    event = json.loads(payload)

    data = event.get("data", {})
    metadata = data.get("metadata", {})
    if event.get("event") in {"charge.success", "subscription.create"}:
        await update_subscription(
            db,
            metadata.get("user_id"),
            active=True,
            plan=metadata.get("plan", "premium"),
            provider="paystack",
            reference=data.get("reference") or data.get("subscription_code"),
        )
    elif event.get("event") in {"subscription.disable", "subscription.not_renew"}:
        await update_subscription(
            db,
            metadata.get("user_id"),
            active=False,
            provider="paystack",
            reference=data.get("subscription_code"),
        )

    return {"status": "success"}

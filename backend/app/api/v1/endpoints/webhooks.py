"""Webhooks endpoints for Stripe and Paystack."""

import logging
from fastapi import APIRouter, Request, HTTPException, Depends
from typing import Dict, Any

from app.core.config import settings
from app.core.deps import get_db
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)
router = APIRouter()

import stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


@router.post("/stripe")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Stripe webhooks."""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    # In production, use STRIPE_WEBHOOK_SECRET
    # endpoint_secret = settings.STRIPE_WEBHOOK_SECRET
    
    try:
        # For testing without verification, parse JSON
        # event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        import json
        event = json.loads(payload)
    except ValueError as e:
        logger.error("Invalid Stripe payload")
        raise HTTPException(status_code=400, detail="Invalid payload")
    except Exception as e:
        logger.error(f"Stripe Webhook error: {e}")
        raise HTTPException(status_code=400, detail="Webhook error")

    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        # customer_email = session.get('customer_details', {}).get('email')
        # metadata = session.get('metadata', {})
        # user_id = metadata.get('user_id')
        logger.info(f"Stripe payment successful for session: {session.get('id')}")
        # Update user tier in DB here
        
    elif event['type'] == 'customer.subscription.deleted':
        subscription = event['data']['object']
        logger.info(f"Stripe subscription canceled: {subscription.get('id')}")
        # Downgrade user tier here

    return {"status": "success"}


@router.post("/paystack")
async def paystack_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle Paystack webhooks."""
    # Paystack sends POST with JSON payload. We should verify HMAC signature.
    import hmac
    import hashlib
    
    payload = await request.body()
    sig_header = request.headers.get("x-paystack-signature")
    
    if not sig_header:
        raise HTTPException(status_code=400, detail="Missing signature")
        
    # Verify signature
    secret = bytes(settings.PAYSTACK_SECRET_KEY, 'utf-8')
    computed_sig = hmac.new(secret, payload, hashlib.sha512).hexdigest()
    
    if computed_sig != sig_header:
        # In dev mode, we might bypass this if testing locally without ngrok
        if settings.is_production:
            logger.warning("Invalid Paystack signature")
            raise HTTPException(status_code=400, detail="Invalid signature")
            
    import json
    event = json.loads(payload)
    
    if event.get('event') == 'charge.success':
        data = event['data']
        # reference = data.get('reference')
        # customer_email = data.get('customer', {}).get('email')
        logger.info(f"Paystack payment successful for reference: {data.get('reference')}")
        # Update user tier in DB here
        
    return {"status": "success"}

"""
Payment integration service — Paystack (Nigeria) + Stripe (Global).

Handles subscription creation, verification, and plan management.
Uses RevenueCat for mobile subscription unification.
"""

from enum import Enum
from typing import Dict, Optional
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException

from app.core.config import settings


class SubscriptionPlan(str, Enum):
    FREE = "free"
    PREMIUM = "premium"           # ₦3,500/mo or $5/mo
    DIASPORA = "diaspora"         # $8/mo


class PaymentProvider(str, Enum):
    PAYSTACK = "paystack"
    STRIPE = "stripe"


PLAN_DETAILS = {
    SubscriptionPlan.FREE: {
        "name": "Free",
        "price_ngn": 0,
        "price_usd": 0,
        "features": [
            "3 daily recommendations",
            "Basic calorie info",
            "WhatsApp bot access",
            "Basic Variety Score",
        ],
    },
    SubscriptionPlan.PREMIUM: {
        "name": "Premium",
        "price_ngn": 3500,
        "price_usd": 5,
        "paystack_plan_code": settings.PAYSTACK_PREMIUM_PLAN,
        "stripe_price_id": settings.STRIPE_PREMIUM_PRICE,
        "features": [
            "Unlimited recommendations",
            "Full nutritional macros + micros",
            "Anti-repetition engine with alerts",
            "Novelty gradient control",
            "Weekly Variety Report",
            "Kitchen inventory matching",
            "Medical dietary filters",
            "Meal plan builder",
            "Calorie tracking",
            "Full equivalence explorer",
            "Ad-free experience",
        ],
    },
    SubscriptionPlan.DIASPORA: {
        "name": "Diaspora",
        "price_ngn": 0,
        "price_usd": 8,
        "stripe_price_id": settings.STRIPE_DIASPORA_PRICE,
        "features": [
            "Everything in Premium",
            "Ingredient substitution engine",
            "Where to buy (UK/US/CA stores)",
            "Diaspora-specific onboarding",
            "Priority support",
        ],
    },
}


# ─── Paystack (Nigeria) ─────────────────────────────────

PAYSTACK_SECRET = settings.PAYSTACK_SECRET_KEY
PAYSTACK_BASE = "https://api.paystack.co"


async def paystack_initialize(
    email: str,
    plan_code: str,
    callback_url: str,
    metadata: Optional[Dict] = None,
) -> Dict:
    """Initialize a Paystack subscription payment."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            f"{PAYSTACK_BASE}/transaction/initialize",
            headers={
                "Authorization": f"Bearer {PAYSTACK_SECRET}",
                "Content-Type": "application/json",
            },
            json={
                "email": email,
                "plan": plan_code,
                "callback_url": callback_url,
                "metadata": metadata or {},
            },
        )
        response.raise_for_status()
        data = response.json()
        return {
            "authorization_url": data["data"]["authorization_url"],
            "reference": data["data"]["reference"],
            "provider": "paystack",
        }


async def paystack_verify(reference: str) -> Dict:
    """Verify a Paystack transaction."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            f"{PAYSTACK_BASE}/transaction/verify/{reference}",
            headers={"Authorization": f"Bearer {PAYSTACK_SECRET}"},
        )
        response.raise_for_status()
        data = response.json()["data"]
        return {
            "status": data["status"],
            "amount": data["amount"] / 100,
            "currency": data["currency"],
            "customer_email": data["customer"]["email"],
            "paid_at": data.get("paid_at"),
            "provider": "paystack",
        }


# ─── Stripe (Global) ────────────────────────────────────

STRIPE_SECRET = settings.STRIPE_SECRET_KEY
STRIPE_BASE = "https://api.stripe.com/v1"


async def stripe_create_checkout(
    price_id: str,
    customer_email: str,
    success_url: str,
    cancel_url: str,
    metadata: Optional[Dict] = None,
) -> Dict:
    """Create a Stripe Checkout session for subscription."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            f"{STRIPE_BASE}/checkout/sessions",
            headers={"Authorization": f"Bearer {STRIPE_SECRET}"},
            data={
                "mode": "subscription",
                "payment_method_types[]": "card",
                "line_items[0][price]": price_id,
                "line_items[0][quantity]": "1",
                "customer_email": customer_email,
                "success_url": success_url,
                "cancel_url": cancel_url,
                **({"metadata[user_id]": metadata.get("user_id", "")} if metadata else {}),
                **({"metadata[plan]": metadata.get("plan", "")} if metadata else {}),
                **({"subscription_data[metadata][user_id]": metadata.get("user_id", "")} if metadata else {}),
                **({"subscription_data[metadata][plan]": metadata.get("plan", "")} if metadata else {}),
            },
        )
        response.raise_for_status()
        data = response.json()
        return {
            "checkout_url": data["url"],
            "session_id": data["id"],
            "provider": "stripe",
        }


async def stripe_verify_session(session_id: str) -> Dict:
    """Verify a Stripe checkout session."""
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            f"{STRIPE_BASE}/checkout/sessions/{session_id}",
            headers={"Authorization": f"Bearer {STRIPE_SECRET}"},
        )
        response.raise_for_status()
        data = response.json()
        return {
            "status": data["payment_status"],
            "subscription_id": data.get("subscription"),
            "customer_email": data.get("customer_email"),
            "provider": "stripe",
        }


# ─── Unified Interface ──────────────────────────────────

async def create_subscription(
    email: str,
    plan: SubscriptionPlan,
    country: str = "NG",
    callback_url: str = "",
    user_id: str = "",
) -> Dict:
    """Create a subscription — routes to Paystack (Nigeria) or Stripe (Global)."""
    callback_url = validate_callback_url(callback_url)

    if plan == SubscriptionPlan.FREE:
        return {"status": "active", "plan": "free", "provider": "none"}

    plan_info = PLAN_DETAILS.get(plan, {})

    if country == "NG" and plan != SubscriptionPlan.DIASPORA:
        plan_code = plan_info.get("paystack_plan_code", "")
        if not PAYSTACK_SECRET or not plan_code:
            raise HTTPException(status_code=503, detail="Paystack subscriptions are not configured")
        return await paystack_initialize(
            email, plan_code, callback_url,
            metadata={"user_id": user_id, "plan": plan.value},
        )
    else:
        price_id = plan_info.get("stripe_price_id", "")
        if not STRIPE_SECRET or not price_id:
            raise HTTPException(status_code=503, detail="Stripe subscriptions are not configured")
        return await stripe_create_checkout(
            price_id, email,
            success_url=f"{callback_url}?status=success",
            cancel_url=f"{callback_url}?status=cancelled",
            metadata={"user_id": user_id},
        )


def get_plan_features(plan: SubscriptionPlan) -> Dict:
    """Get plan details and features."""
    return PLAN_DETAILS.get(plan, PLAN_DETAILS[SubscriptionPlan.FREE])


def validate_callback_url(callback_url: str) -> str:
    """Allow payment redirects only to configured application origins."""
    if not callback_url:
        raise HTTPException(status_code=422, detail="A callback URL is required")
    parsed = urlparse(callback_url)
    origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    if parsed.scheme not in {"http", "https"} or origin not in settings.payment_callback_origins:
        raise HTTPException(status_code=422, detail="Callback URL is not allowed")
    return callback_url

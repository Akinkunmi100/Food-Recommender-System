"""Email verification delivery backed by Redis and Resend."""

import logging
import secrets

import httpx

from app.core.config import settings
from app.services.cache_service import get_redis

logger = logging.getLogger(__name__)
TOKEN_TTL_SECONDS = 24 * 60 * 60


async def send_verification_email(email: str) -> str:
    """Create a single-use token and deliver a verification email."""
    redis = await get_redis()
    if redis is None:
        raise RuntimeError("Email verification storage is unavailable")

    token = secrets.token_urlsafe(32)
    await redis.setex(f"email-verification:{token}", TOKEN_TTL_SECONDS, email)
    link = f"{settings.FRONTEND_URL.rstrip('/')}/verify-email?token={token}"

    await _deliver_email(
        email,
        "Verify your NaijaFood AI email",
        (
            "<p>Welcome to NaijaFood AI.</p>"
            f"<p><a href=\"{link}\">Verify your email address</a></p>"
            "<p>This link expires in 24 hours.</p>"
        ),
    )
    return token


async def verify_email_token(token: str) -> str | None:
    """Consume a verification token and return its email."""
    redis = await get_redis()
    if redis is None:
        return None
    key = f"email-verification:{token}"
    email = await redis.get(key)
    if email:
        await redis.delete(key)
    return email


async def send_password_reset_email(email: str) -> str:
    """Create and deliver a single-use password reset token."""
    redis = await get_redis()
    if redis is None:
        raise RuntimeError("Password reset storage is unavailable")
    token = secrets.token_urlsafe(32)
    await redis.setex(f"password-reset:{token}", 60 * 60, email)
    link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password?token={token}"
    await _deliver_email(
        email,
        "Reset your NaijaFood AI password",
        (
            f"<p><a href=\"{link}\">Reset your password</a></p>"
            "<p>This link expires in one hour.</p>"
        ),
    )
    return token


async def consume_password_reset_token(token: str) -> str | None:
    """Consume a password reset token and return its email."""
    redis = await get_redis()
    if redis is None:
        return None
    key = f"password-reset:{token}"
    email = await redis.get(key)
    if email:
        await redis.delete(key)
    return email


async def _deliver_email(email: str, subject: str, html: str) -> None:
    if not settings.RESEND_API_KEY:
        if settings.is_production:
            raise RuntimeError("Email delivery is not configured")
        logger.warning("Email delivery is not configured; email was not sent")
        return
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
            json={
                "from": settings.EMAIL_FROM,
                "to": [email],
                "subject": subject,
                "html": html,
            },
        )
        response.raise_for_status()

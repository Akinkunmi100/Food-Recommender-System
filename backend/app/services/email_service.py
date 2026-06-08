"""Email verification and sending service (Mock)."""

import logging
import smtplib
from email.message import EmailMessage
import secrets
from datetime import datetime, timedelta, timezone

logger = logging.getLogger(__name__)

# In-memory store for verification tokens (mock for now, use Redis in production)
_verification_tokens = {}


async def send_verification_email(email: str) -> str:
    """Generate a token and send a verification email."""
    # Generate a random 64-character token
    token = secrets.token_hex(32)
    
    # Store token with expiration (24 hours)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=24)
    _verification_tokens[token] = {
        "email": email,
        "expires_at": expires_at
    }

    # Simulate sending email
    link = f"http://localhost:3000/verify-email?token={token}"
    logger.info("MOCK EMAIL SENT to %s: Please verify your email by clicking: %s", email, link)
    
    # In a real app, integrate SendGrid, Resend, or standard smtplib here
    # msg = EmailMessage()
    # msg.set_content(f"Click the link to verify: {link}")
    # msg['Subject'] = 'Verify your NaijaFood AI account'
    # msg['From'] = 'hello@naijafood.ai'
    # msg['To'] = email
    
    return token


async def verify_email_token(token: str) -> str | None:
    """Verify a token and return the associated email if valid."""
    record = _verification_tokens.get(token)
    if not record:
        return None
    
    if datetime.now(timezone.utc) > record["expires_at"]:
        del _verification_tokens[token]
        return None
        
    email = record["email"]
    del _verification_tokens[token] # Single use
    return email

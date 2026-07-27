"""
Transactional email via Resend.

If RESEND_API_KEY is not configured, send_password_reset_email() is a no-op
that returns False — callers (the forgot-password route) fall back to
echoing the reset token in the API response, but ONLY when
ENVIRONMENT=development. In production with no Resend key configured,
the reset flow would silently fail to notify the user — this is flagged
loudly in logs so it doesn't go unnoticed.

NOTE ON TESTING: this sandbox has no network access to Resend's API, so
the actual HTTP call has not been exercised against the real service.
What's verified (see tests/test_email_service.py): the email content is
built correctly, and the fallback/no-op path when unconfigured works.
Verify the real send once RESEND_API_KEY is live in your environment.
"""
import logging

import resend

from app.config import settings

logger = logging.getLogger("tradevision.email")

resend.api_key = settings.RESEND_API_KEY


def _build_reset_email(to_email: str, reset_token: str) -> dict:
    reset_link = f"{settings.FRONTEND_URL}/reset-password?token={reset_token}"
    return {
        "from": settings.EMAIL_FROM,
        "to": [to_email],
        "subject": "Reset your TradeVision AI password",
        "html": f"""
            <div style="font-family: sans-serif; max-width: 480px; margin: 0 auto;">
                <h2 style="color: #D4AF37;">Reset your password</h2>
                <p>We received a request to reset your TradeVision AI password.
                This link expires in 1 hour.</p>
                <p>
                    <a href="{reset_link}"
                       style="display:inline-block; background:#D4AF37; color:#0A0A0B;
                              padding:10px 20px; border-radius:6px; text-decoration:none;
                              font-weight:600;">
                        Reset Password
                    </a>
                </p>
                <p style="color:#888; font-size:13px;">
                    If you didn't request this, you can safely ignore this email.
                </p>
            </div>
        """,
    }


def send_password_reset_email(to_email: str, reset_token: str) -> bool:
    """Returns True if the send was attempted and accepted by Resend,
    False if email isn't configured or the send failed. Never raises —
    a failed email should not break the forgot-password request itself."""
    if not settings.resend_configured:
        logger.warning(
            "RESEND_API_KEY not configured — password reset email NOT sent to %s", to_email
        )
        return False

    try:
        resend.Emails.send(_build_reset_email(to_email, reset_token))
        return True
    except Exception:
        logger.exception("Failed to send password reset email to %s", to_email)
        return False

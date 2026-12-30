"""Optional SMTP email delivery service using Python stdlib smtplib.

Works with both:
- Unauthenticated local/LAN mail relays (e.g. port 25, SMTP_USE_TLS=false)
- Authenticated STARTTLS (port 587) or implicit SSL/TLS (port 465) relays

When SMTP_HOST or SMTP_FROM_EMAIL is blank, all send helpers safely no-op.
"""
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr
import logging
import smtplib
import ssl
from typing import Optional, Tuple

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_email(
    to_email: str,
    subject: str,
    body_text: str,
) -> Tuple[bool, Optional[str]]:
    """Send a plain-text email via the configured SMTP relay.

    Returns (True, None) on success or (False, error_message) on failure.
    """
    settings = get_settings()
    if not settings.smtp_configured:
        return False, "SMTP is not configured."

    host = settings.smtp_host.strip()
    port = settings.smtp_port
    from_email = settings.smtp_from_email.strip()
    from_name = settings.effective_smtp_from_name
    username = (settings.smtp_username or "").strip()
    password = settings.smtp_password or ""
    timeout = max(1, int(settings.smtp_timeout_seconds or 10))

    msg = EmailMessage()
    msg["From"] = formataddr((from_name, from_email))
    msg["To"] = to_email.strip()
    msg["Subject"] = subject
    msg.set_content(body_text)

    try:
        if settings.smtp_use_ssl:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, timeout=timeout, context=context) as server:
                if username:
                    server.login(username, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=timeout) as server:
                server.ehlo()
                if settings.smtp_use_tls:
                    context = ssl.create_default_context()
                    server.starttls(context=context)
                    server.ehlo()
                if username:
                    server.login(username, password)
                server.send_message(msg)
        return True, None
    except Exception as exc:
        # Log the error without exposing credentials
        logger.warning("Failed to send email via %s:%s: %s", host, port, exc)
        return False, str(exc) or "Failed to send email via SMTP relay."


def _format_expiry(expires_at: datetime) -> str:
    return expires_at.strftime("%Y-%m-%d %H:%M UTC")


def send_invite_email(
    to_email: str,
    display_name: str,
    inviter_name: str,
    invite_url: str,
    expires_at: datetime,
) -> Tuple[bool, Optional[str]]:
    settings = get_settings()
    app_title = settings.effective_smtp_from_name
    subject = f"You're invited to {app_title}"
    body = (
        f"Hi {display_name},\n\n"
        f"{inviter_name} invited you to join {app_title}.\n\n"
        f"Accept your invitation using this one-time link:\n"
        f"{invite_url}\n\n"
        f"This link expires on {_format_expiry(expires_at)}.\n"
    )
    return send_email(to_email, subject, body)


def send_password_reset_email(
    to_email: str,
    display_name: str,
    reset_url: str,
    expires_at: datetime,
) -> Tuple[bool, Optional[str]]:
    settings = get_settings()
    app_title = settings.effective_smtp_from_name
    subject = f"Password reset link for {app_title}"
    body = (
        f"Hi {display_name},\n\n"
        f"An administrator generated a one-time password reset link for your {app_title} account:\n\n"
        f"{reset_url}\n\n"
        f"This link expires on {_format_expiry(expires_at)}.\n"
        f"If you did not expect this email, you can safely ignore it.\n"
    )
    return send_email(to_email, subject, body)


def send_test_email(
    to_email: str,
    display_name: str,
) -> Tuple[bool, Optional[str]]:
    settings = get_settings()
    app_title = settings.effective_smtp_from_name
    subject = f"{app_title} — SMTP test email"
    body = (
        f"Hi {display_name},\n\n"
        f"This is a test email from {app_title}.\n"
        f"Your SMTP relay ({settings.smtp_host.strip()}:{settings.smtp_port}) is configured and working.\n"
    )
    return send_email(to_email, subject, body)

"""Optional SMTP email delivery service using Python stdlib smtplib.

Works with both:
- Unauthenticated local/LAN mail relays (e.g. port 25, TLS disabled)
- Authenticated STARTTLS (port 587) or implicit SSL/TLS (port 465) relays

When SMTP host or from email is blank, all send helpers safely no-op.
"""
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr
import logging
import smtplib
import ssl
from typing import Optional, Tuple

from sqlmodel import Session

from app.services.runtime_settings import get_effective_smtp

logger = logging.getLogger(__name__)


def send_email(
    to_email: str,
    subject: str,
    body_text: str,
    *,
    session: Optional[Session] = None,
) -> Tuple[bool, Optional[str]]:
    """Send a plain-text email via the configured SMTP relay.

    Returns (True, None) on success or (False, error_message) on failure.
    """
    smtp = get_effective_smtp(session)
    if not smtp.configured:
        return False, "SMTP is not configured."

    host = smtp.host
    port = smtp.port
    from_email = smtp.from_email
    from_name = smtp.effective_from_name
    username = smtp.username
    password = smtp.password
    timeout = smtp.timeout_seconds

    msg = EmailMessage()
    msg["From"] = formataddr((from_name, from_email))
    msg["To"] = to_email.strip()
    msg["Subject"] = subject
    msg.set_content(body_text)

    try:
        if smtp.use_ssl:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, timeout=timeout, context=context) as server:
                if username:
                    server.login(username, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=timeout) as server:
                server.ehlo()
                if smtp.use_tls:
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
    *,
    group_name: Optional[str] = None,
    existing_user: bool = False,
    session: Optional[Session] = None,
) -> Tuple[bool, Optional[str]]:
    app_title = "Movie Night"
    target_label = (
        f"{group_name} on {app_title}"
        if group_name and group_name.strip().lower() != app_title.lower()
        else (group_name or app_title)
    )
    subject = f"You're invited to join {target_label}"
    if existing_user:
        action_line = (
            "Open Movie Night using this one-time link "
            "(or check Notifications in the app) to accept:"
        )
    else:
        action_line = "Create your account using this one-time link:"
    body = (
        f"Hi {display_name},\n\n"
        f"{inviter_name} invited you to join {target_label}.\n\n"
        f"{action_line}\n"
        f"{invite_url}\n\n"
        f"This link expires on {_format_expiry(expires_at)}.\n"
    )
    return send_email(to_email, subject, body, session=session)


def send_password_reset_email(
    to_email: str,
    display_name: str,
    reset_url: str,
    expires_at: datetime,
    *,
    self_service: bool = False,
    session: Optional[Session] = None,
) -> Tuple[bool, Optional[str]]:
    smtp = get_effective_smtp(session)
    app_title = smtp.effective_from_name
    subject = f"Password reset link for {app_title}"
    intro = (
        f"Someone requested a one-time password reset link for your {app_title} account:"
        if self_service
        else f"An administrator generated a one-time password reset link for your {app_title} account:"
    )
    body = (
        f"Hi {display_name},\n\n"
        f"{intro}\n\n"
        f"{reset_url}\n\n"
        f"This link expires on {_format_expiry(expires_at)}.\n"
        f"If you did not expect this email, you can safely ignore it.\n"
    )
    return send_email(to_email, subject, body, session=session)


def send_test_email(
    to_email: str,
    display_name: str,
    *,
    session: Optional[Session] = None,
) -> Tuple[bool, Optional[str]]:
    smtp = get_effective_smtp(session)
    app_title = smtp.effective_from_name
    subject = f"{app_title} — SMTP test email"
    body = (
        f"Hi {display_name},\n\n"
        f"This is a test email from {app_title}.\n"
        f"Your SMTP relay ({smtp.host}:{smtp.port}) is configured and working.\n"
    )
    return send_email(to_email, subject, body, session=session)

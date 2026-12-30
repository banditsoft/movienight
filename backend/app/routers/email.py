"""Admin endpoints for checking optional SMTP status and sending a test email."""
from fastapi import APIRouter, Depends, HTTPException

from app.core.config import get_settings
from app.core.security import require_admin
from app.models import User
from app.schemas import EmailStatusOut
from app.services.email import send_test_email

router = APIRouter(prefix="/admin/email", tags=["Admin Email"])


@router.get("/status", response_model=EmailStatusOut)
def get_email_status(_admin: User = Depends(require_admin)):
    settings = get_settings()
    configured = settings.smtp_configured
    return EmailStatusOut(
        configured=configured,
        host=settings.smtp_host.strip() if configured else None,
        port=settings.smtp_port if configured else None,
        from_email=settings.smtp_from_email.strip() if configured else None,
        use_tls=settings.smtp_use_tls,
        use_ssl=settings.smtp_use_ssl,
    )


@router.post("/test")
def test_email(admin: User = Depends(require_admin)):
    settings = get_settings()
    if not settings.smtp_configured:
        raise HTTPException(
            status_code=400,
            detail="SMTP is not configured. Set SMTP_HOST and SMTP_FROM_EMAIL to enable email.",
        )
    ok, error = send_test_email(admin.email, admin.display_name)
    if not ok:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to send test email: {error or 'Unknown SMTP error'}",
        )
    return {"ok": True, "sent_to": admin.email}

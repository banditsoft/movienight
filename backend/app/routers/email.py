"""Admin endpoints for checking optional SMTP status and sending a test email."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.core.database import get_session
from app.core.security import require_admin
from app.models import User
from app.schemas import EmailStatusOut
from app.services.email import send_test_email
from app.services.runtime_settings import get_effective_smtp

router = APIRouter(prefix="/admin/email", tags=["Admin Email"])


@router.get("/status", response_model=EmailStatusOut)
def get_email_status(
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    smtp = get_effective_smtp(session)
    configured = smtp.configured
    return EmailStatusOut(
        configured=configured,
        host=smtp.host if configured else None,
        port=smtp.port if configured else None,
        from_email=smtp.from_email if configured else None,
        use_tls=smtp.use_tls,
        use_ssl=smtp.use_ssl,
    )


@router.post("/test")
def test_email(
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    smtp = get_effective_smtp(session)
    if not smtp.configured:
        raise HTTPException(
            status_code=400,
            detail="SMTP is not configured. Configure SMTP Host and From Email in Settings -> Admin.",
        )
    ok, error = send_test_email(admin.email, admin.display_name, session=session)
    if not ok:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to send test email: {error or 'Unknown SMTP error'}",
        )
    return {"ok": True, "sent_to": admin.email}

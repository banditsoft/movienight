"""Admin-only runtime settings endpoints (branding, SMTP, TMDB key, VAPID subject, sessions)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.core.database import get_session
from app.core.security import require_admin
from app.models import User
from app.schemas import AdminSettingsOut, AdminSettingsUpdateRequest
from app.services.runtime_settings import (
    get_admin_settings_snapshot,
    revoke_all_sessions,
    save_admin_settings,
)

router = APIRouter(prefix="/admin", tags=["Admin Settings"])


@router.get("/settings", response_model=AdminSettingsOut)
def get_admin_settings(
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    return AdminSettingsOut(**get_admin_settings_snapshot(session))


@router.put("/settings", response_model=AdminSettingsOut)
def update_admin_settings(
    payload: AdminSettingsUpdateRequest,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    updates = payload.model_dump(exclude_unset=True)
    try:
        return AdminSettingsOut(**save_admin_settings(session, updates))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/sessions/logout-all")
def logout_all_sessions(
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    ts = revoke_all_sessions(session)
    return {"ok": True, "tokens_valid_after": ts}

"""Admin invitation management endpoints."""
from datetime import timedelta
import secrets
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import require_admin
from app.models import Invite, User, utcnow
from app.schemas import InviteCreate, InviteOut, InviteValidationOut
from app.services.email import send_invite_email
from app.services.helpers import deleted_user_brief, user_to_brief
from app.services.runtime_settings import get_effective_smtp

router = APIRouter(prefix="/invites", tags=["Invites"])


def _invite_out(invite: Invite, inviter: User | None, *, email_sent: bool = False) -> InviteOut:
    settings = get_settings()
    now = utcnow()
    base = settings.app_base_url.rstrip("/")
    return InviteOut(
        id=invite.id,  # type: ignore[arg-type]
        token=invite.token,
        display_name=invite.display_name,
        email=invite.email,
        invite_url=f"{base}/register?token={invite.token}",
        invited_by=user_to_brief(inviter) if inviter else deleted_user_brief(),
        expires_at=invite.expires_at,
        used_at=invite.used_at,
        is_expired=invite.used_at is None and invite.expires_at < now,
        is_used=invite.used_at is not None,
        email_sent=email_sent,
        created_at=invite.created_at,
    )


@router.get("/validate/{token}", response_model=InviteValidationOut)
def validate_invite(token: str, session: Session = Depends(get_session)):
    invite = session.exec(select(Invite).where(Invite.token == token.strip())).first()
    if not invite:
        return InviteValidationOut(valid=False, message="Invitation link not found.")
    if invite.used_at is not None:
        return InviteValidationOut(valid=False, message="This invitation has already been used.")
    if invite.expires_at < utcnow():
        return InviteValidationOut(valid=False, message="This invitation has expired.")
    return InviteValidationOut(
        valid=True,
        display_name=invite.display_name,
        email=invite.email,
        expires_at=invite.expires_at,
    )


@router.get("", response_model=List[InviteOut])
def list_invites(
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    invites = session.exec(select(Invite).order_by(Invite.created_at.desc())).all()
    if not invites:
        return []
    inviter_ids = {inv.invited_by_user_id for inv in invites if inv.invited_by_user_id is not None}
    user_map = {}
    if inviter_ids:
        users = session.exec(select(User).where(User.id.in_(inviter_ids))).all()  # type: ignore[attr-defined]
        user_map = {u.id: u for u in users}
    return [
        _invite_out(inv, user_map.get(inv.invited_by_user_id) if inv.invited_by_user_id is not None else None)
        for inv in invites
    ]


@router.post("", response_model=InviteOut, status_code=status.HTTP_201_CREATED)
def create_invite(
    payload: InviteCreate,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    now = utcnow()
    email = payload.email.strip().lower() if payload.email else None
    if email:
        if session.exec(select(User).where(User.email == email)).first():
            raise HTTPException(status_code=400, detail="A member with this email already exists")

        existing = session.exec(
            select(Invite).where(Invite.email == email, Invite.used_at.is_(None))  # type: ignore[union-attr]
        ).first()
        if existing and existing.expires_at > now:
            raise HTTPException(status_code=400, detail="An active invite already exists for this email")

    settings = get_settings()
    invite = Invite(
        token=secrets.token_urlsafe(32),
        display_name=payload.display_name.strip(),
        email=email,
        invited_by_user_id=admin.id,  # type: ignore[arg-type]
        expires_at=now + timedelta(days=settings.invite_expire_days),
        created_at=now,
    )
    session.add(invite)
    session.commit()
    session.refresh(invite)

    base = settings.app_base_url.rstrip("/")
    invite_url = f"{base}/register?token={invite.token}"
    email_sent = False
    if invite.email and get_effective_smtp(session).configured:
        email_sent, _ = send_invite_email(
            to_email=invite.email,
            display_name=invite.display_name,
            inviter_name=admin.display_name,
            invite_url=invite_url,
            expires_at=invite.expires_at,
            session=session,
        )

    return _invite_out(invite, admin, email_sent=email_sent)


@router.delete("/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invite(
    invite_id: int,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    invite = session.get(Invite, invite_id)
    if not invite:
        raise HTTPException(status_code=404, detail="Invite not found")
    session.delete(invite)
    session.commit()

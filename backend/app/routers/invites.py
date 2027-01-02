"""Group-scoped invitation management and invite acceptance endpoints."""
from datetime import timedelta
import secrets
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, delete, select

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import GroupContext, get_current_user, require_group_admin
from app.models import Group, GroupMember, Invite, Notification, User, utcnow
from app.routers.groups import _group_counts, serialize_group
from app.schemas import (
    InviteAcceptRequest,
    InviteAcceptResponse,
    InviteCreate,
    InviteOut,
    InviteValidationOut,
)
from app.services.email import send_invite_email
from app.services.helpers import deleted_user_brief, user_to_brief
from app.services.notifications import notify_group_invite
from app.services.runtime_settings import get_effective_smtp

router = APIRouter(prefix="/invites", tags=["Invites"])


def _invite_out(
    invite: Invite,
    inviter: User | None,
    group_name: str,
) -> InviteOut:
    settings = get_settings()
    now = utcnow()
    base = settings.app_base_url.rstrip("/")
    return InviteOut(
        id=invite.id,  # type: ignore[arg-type]
        group_id=invite.group_id,
        group_name=group_name,
        token=invite.token,
        display_name=invite.display_name,
        email=invite.email,
        invite_url=f"{base}/register?token={invite.token}",
        invited_by=user_to_brief(inviter) if inviter else deleted_user_brief(),
        expires_at=invite.expires_at,
        used_at=invite.used_at,
        is_expired=invite.used_at is None and invite.expires_at < now,
        is_used=invite.used_at is not None,
        email_sent=invite.email_sent_at is not None,
        email_sent_at=invite.email_sent_at,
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
    group = session.get(Group, invite.group_id)
    if not group:
        return InviteValidationOut(valid=False, message="The movie group for this invitation no longer exists.")
    account_exists = False
    if invite.email:
        existing_user = session.exec(
            select(User.id).where(User.email == invite.email.strip().lower())
        ).first()
        account_exists = existing_user is not None
    return InviteValidationOut(
        valid=True,
        group_id=group.id,
        group_name=group.name,
        display_name=invite.display_name,
        email=invite.email,
        expires_at=invite.expires_at,
        account_exists=account_exists,
    )


@router.post("/accept", response_model=InviteAcceptResponse)
def accept_invite(
    payload: InviteAcceptRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Redeem an invite token for an already signed-in user to join a group."""
    invite = session.exec(
        select(Invite).where(Invite.token == payload.token.strip())
    ).first()
    if not invite:
        raise HTTPException(status_code=400, detail="Invalid invitation token")
    if invite.used_at is not None:
        raise HTTPException(status_code=400, detail="This invitation has already been used")
    if invite.expires_at < utcnow():
        raise HTTPException(status_code=400, detail="This invitation has expired")

    group = session.get(Group, invite.group_id)
    if not group:
        raise HTTPException(status_code=404, detail="The movie group for this invitation no longer exists")

    if invite.email and invite.email.strip().lower() != current_user.email.strip().lower():
        raise HTTPException(
            status_code=403,
            detail="This invitation was created for a different email address",
        )

    existing_mem = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == invite.group_id,
            GroupMember.user_id == current_user.id,
        )
    ).first()

    now = utcnow()
    already_member = existing_mem is not None
    if existing_mem is None:
        membership = GroupMember(
            group_id=invite.group_id,
            user_id=current_user.id,  # type: ignore[arg-type]
            is_admin=False,
            joined_at=now,
        )
        session.add(membership)
    else:
        membership = existing_mem

    invite.used_at = now
    invite.used_by_user_id = current_user.id
    session.add(invite)
    session.exec(
        delete(Notification).where(
            Notification.type == "group_invite",
            Notification.link == f"/register?token={invite.token}",
        )
    )
    session.commit()
    session.refresh(membership)

    gid = group.id  # type: ignore[assignment]
    member_counts, movie_counts = _group_counts(session, [gid])
    return InviteAcceptResponse(
        group=serialize_group(
            group,
            current_user,
            membership,
            member_count=member_counts.get(gid, 0),
            movie_count=movie_counts.get(gid, 0),
        ),
        already_member=already_member,
    )


@router.get("", response_model=List[InviteOut])
def list_invites(
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    invites = session.exec(
        select(Invite)
        .where(Invite.group_id == ctx.group_id)
        .order_by(Invite.created_at.desc())
    ).all()
    if not invites:
        return []
    inviter_ids = {inv.invited_by_user_id for inv in invites if inv.invited_by_user_id is not None}
    user_map = {}
    if inviter_ids:
        users = session.exec(select(User).where(User.id.in_(inviter_ids))).all()  # type: ignore[attr-defined]
        user_map = {u.id: u for u in users}
    return [
        _invite_out(
            inv,
            user_map.get(inv.invited_by_user_id) if inv.invited_by_user_id is not None else None,
            ctx.group.name,
        )
        for inv in invites
    ]


@router.post("", response_model=InviteOut, status_code=status.HTTP_201_CREATED)
def create_invite(
    payload: InviteCreate,
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    now = utcnow()
    email = payload.email.strip().lower() if payload.email else None
    existing_user: User | None = None
    if email:
        existing_user = session.exec(select(User).where(User.email == email)).first()
        if existing_user and existing_user.id is not None:
            already_in_group = session.exec(
                select(GroupMember).where(
                    GroupMember.group_id == ctx.group_id,
                    GroupMember.user_id == existing_user.id,
                )
            ).first()
            if already_in_group:
                raise HTTPException(
                    status_code=400,
                    detail="A member with this email is already in this group",
                )

        existing = session.exec(
            select(Invite).where(
                Invite.group_id == ctx.group_id,
                Invite.email == email,
                Invite.used_at.is_(None),  # type: ignore[union-attr]
            )
        ).first()
        if existing and existing.expires_at > now:
            raise HTTPException(
                status_code=400,
                detail="An active invite already exists for this email in this group",
            )

    settings = get_settings()
    invite = Invite(
        group_id=ctx.group_id,
        token=secrets.token_urlsafe(32),
        display_name=payload.display_name.strip(),
        email=email,
        invited_by_user_id=ctx.user.id,  # type: ignore[arg-type]
        expires_at=now + timedelta(days=settings.invite_expire_days),
        created_at=now,
    )
    session.add(invite)
    session.commit()
    session.refresh(invite)

    if existing_user and existing_user.is_active:
        notify_group_invite(session, ctx.user, existing_user, ctx.group, invite.token)

    base = settings.app_base_url.rstrip("/")
    invite_url = f"{base}/register?token={invite.token}"
    if invite.email and get_effective_smtp(session).configured:
        sent_ok, _ = send_invite_email(
            to_email=invite.email,
            display_name=invite.display_name,
            inviter_name=ctx.user.display_name,
            invite_url=invite_url,
            expires_at=invite.expires_at,
            group_name=ctx.group.name,
            existing_user=existing_user is not None,
            session=session,
        )
        if sent_ok:
            invite.email_sent_at = utcnow()
            session.add(invite)
            session.commit()
            session.refresh(invite)

    return _invite_out(invite, ctx.user, ctx.group.name)


@router.post("/{invite_id}/resend", response_model=InviteOut)
def resend_invite_email(
    invite_id: int,
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    """Group Admin or Server Admin: (re)send an invitation email for an active invite."""
    invite = session.get(Invite, invite_id)
    if not invite or invite.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Invite not found")
    if invite.used_at is not None:
        raise HTTPException(status_code=400, detail="This invitation has already been used")
    if invite.expires_at < utcnow():
        raise HTTPException(status_code=400, detail="This invitation has expired")
    if not invite.email:
        raise HTTPException(status_code=400, detail="This invitation does not have an email address")
    if not get_effective_smtp(session).configured:
        raise HTTPException(status_code=400, detail="Email / SMTP is not configured on this server")

    existing_user = session.exec(
        select(User.id).where(User.email == invite.email.strip().lower())
    ).first()

    settings = get_settings()
    base = settings.app_base_url.rstrip("/")
    invite_url = f"{base}/register?token={invite.token}"
    sent_ok, err = send_invite_email(
        to_email=invite.email,
        display_name=invite.display_name,
        inviter_name=ctx.user.display_name,
        invite_url=invite_url,
        expires_at=invite.expires_at,
        group_name=ctx.group.name,
        existing_user=existing_user is not None,
        session=session,
    )
    if not sent_ok:
        raise HTTPException(status_code=502, detail=err or "Failed to send invite email")

    invite.email_sent_at = utcnow()
    session.add(invite)
    session.commit()
    session.refresh(invite)

    inviter = session.get(User, invite.invited_by_user_id) if invite.invited_by_user_id is not None else None
    return _invite_out(invite, inviter, ctx.group.name)


@router.delete("/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invite(
    invite_id: int,
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    invite = session.get(Invite, invite_id)
    if not invite or invite.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Invite not found")
    session.exec(
        delete(Notification).where(
            Notification.type == "group_invite",
            Notification.link == f"/register?token={invite.token}",
        )
    )
    session.delete(invite)
    session.commit()

"""Authentication endpoints: login, invite-based register, me, heartbeat."""
from datetime import timedelta
import secrets

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from app.models import Group, GroupMember, Invite, Notification, PasswordResetToken, User, UserSettings, utcnow
from app.schemas import (
    ForgotPasswordRequest,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetValidationOut,
    RegisterRequest,
    SetupRequest,
    TokenResponse,
    UserOut,
)
from app.services.email import send_password_reset_email
from app.services.runtime_settings import get_effective_branding, get_effective_smtp
from app.services.backup import (
    MAX_BACKUP_BYTES,
    BackupValidationError,
    parse_backup_bytes,
    restore_backup,
)
from app.services.helpers import is_user_online, pick_avatar_color

router = APIRouter(prefix="/auth", tags=["Auth"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,  # type: ignore[arg-type]
        email=user.email,
        display_name=user.display_name,
        avatar_color=user.avatar_color,
        is_active=user.is_active,
        is_admin=user.is_admin,
        is_online=is_user_online(user.last_seen_at),
        last_seen_at=user.last_seen_at,
        created_at=user.created_at,
    )


@router.get("/bootstrap-status")
def bootstrap_status(session: Session = Depends(get_session)):
    """Returns whether at least one user exists (safe public check for setup/login screens)."""
    first_user = session.exec(select(User.id)).first()
    return {"has_users": first_user is not None}


@router.post("/setup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def first_run_setup(payload: SetupRequest, session: Session = Depends(get_session)):
    """One-time initial admin creation. Permanently locked once any user exists."""
    if session.exec(select(User.id)).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Initial setup has already been completed",
        )

    now = utcnow()
    user = User(
        email=payload.email.strip().lower(),
        display_name=payload.display_name.strip(),
        password_hash=hash_password(payload.password),
        avatar_color=pick_avatar_color(payload.display_name),
        is_active=True,
        is_admin=True,
        last_seen_at=now,
        created_at=now,
        updated_at=now,
    )
    try:
        session.add(user)
        session.commit()
        session.refresh(user)
    except IntegrityError as exc:
        session.rollback()
        if session.exec(select(User.id)).first() is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Initial setup has already been completed",
            )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error during setup",
        )

    session.add(UserSettings(user_id=user.id))  # type: ignore[arg-type]

    branding = get_effective_branding(session)
    initial_group_name = (payload.group_name or "").strip() or branding["sidebar_heading"] or "Movie Night"
    group = Group(
        name=initial_group_name,
        movie_list_heading=branding["movie_list_heading"],
        logo_url=branding["sidebar_logo_url"],
        picker_max_nominations=1,
        created_by_user_id=user.id,
        created_at=now,
        updated_at=now,
    )
    session.add(group)
    session.flush()
    session.add(
        GroupMember(
            group_id=group.id,  # type: ignore[arg-type]
            user_id=user.id,  # type: ignore[arg-type]
            is_admin=True,
            joined_at=now,
        )
    )
    session.commit()
    session.refresh(group)

    token = create_access_token(user.id)  # type: ignore[arg-type]
    return TokenResponse(access_token=token, user=_user_out(user), joined_group_id=group.id)


@router.post("/setup/restore")
async def first_run_restore(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
):
    """One-time disaster recovery restore. Permanently locked once any user exists."""
    if session.exec(select(User.id)).first() is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Initial setup has already been completed",
        )

    raw = await file.read(MAX_BACKUP_BYTES + 1)
    if len(raw) > MAX_BACKUP_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Backup file exceeds the 25 MB limit.",
        )

    try:
        payload = parse_backup_bytes(raw)
        result = restore_backup(session, payload)
    except BackupValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {
        "message": "Backup restored successfully. You can now sign in with your existing account.",
        **result,
    }


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, session: Session = Depends(get_session)):
    email = payload.email.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    now = utcnow()
    joined_group_id = None
    if payload.invite_token and payload.invite_token.strip():
        invite = session.exec(
            select(Invite).where(Invite.token == payload.invite_token.strip())
        ).first()
        if not invite:
            raise HTTPException(status_code=400, detail="Invalid invitation token")
        if invite.used_at is not None:
            raise HTTPException(status_code=400, detail="This invitation has already been used")
        if invite.expires_at < now:
            raise HTTPException(status_code=400, detail="This invitation has expired")
        group = session.get(Group, invite.group_id)
        if not group:
            raise HTTPException(status_code=404, detail="The movie group for this invitation no longer exists")
        if invite.email and invite.email.strip().lower() != user.email.strip().lower():
            raise HTTPException(
                status_code=403,
                detail="This invitation was created for a different email address",
            )
        existing_mem = session.exec(
            select(GroupMember).where(
                GroupMember.group_id == invite.group_id,
                GroupMember.user_id == user.id,
            )
        ).first()
        if not existing_mem:
            session.add(
                GroupMember(
                    group_id=invite.group_id,
                    user_id=user.id,  # type: ignore[arg-type]
                    is_admin=False,
                    joined_at=now,
                )
            )
        invite.used_at = now
        invite.used_by_user_id = user.id
        session.add(invite)
        session.exec(
            delete(Notification).where(
                Notification.type == "group_invite",
                Notification.link == f"/register?token={invite.token}",
            )
        )
        joined_group_id = invite.group_id

    user.last_seen_at = now
    session.add(user)
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id)  # type: ignore[arg-type]
    return TokenResponse(access_token=token, user=_user_out(user), joined_group_id=joined_group_id)


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_with_invite(payload: RegisterRequest, session: Session = Depends(get_session)):
    invite = session.exec(
        select(Invite).where(Invite.token == payload.token.strip())
    ).first()
    if not invite:
        raise HTTPException(status_code=400, detail="Invalid invitation token")
    if invite.used_at is not None:
        raise HTTPException(status_code=400, detail="This invitation has already been used")
    if invite.expires_at < utcnow():
        raise HTTPException(status_code=400, detail="This invitation has expired")
    if not session.get(Group, invite.group_id):
        raise HTTPException(status_code=404, detail="The movie group for this invitation no longer exists")

    raw_email = payload.email if payload.email else invite.email
    if not raw_email:
        raise HTTPException(status_code=422, detail="Email address is required")
    email = raw_email.strip().lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists. Sign in instead to accept this invitation.",
        )

    display_name = payload.display_name.strip()
    if not display_name:
        raise HTTPException(status_code=422, detail="Display name cannot be empty")

    now = utcnow()
    user = User(
        email=email,
        display_name=display_name,
        password_hash=hash_password(payload.password),
        avatar_color=pick_avatar_color(payload.display_name),
        is_active=True,
        is_admin=False,
        last_seen_at=now,
        created_at=now,
        updated_at=now,
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    invite.used_at = now
    invite.used_by_user_id = user.id
    session.add(invite)
    session.add(UserSettings(user_id=user.id))  # type: ignore[arg-type]
    session.add(
        GroupMember(
            group_id=invite.group_id,
            user_id=user.id,  # type: ignore[arg-type]
            is_admin=False,
            joined_at=now,
        )
    )
    session.commit()

    token = create_access_token(user.id)  # type: ignore[arg-type]
    return TokenResponse(access_token=token, user=_user_out(user), joined_group_id=invite.group_id)


@router.get("/me", response_model=UserOut)
def get_me(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    current_user.last_seen_at = utcnow()
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return _user_out(current_user)


@router.post("/heartbeat")
def heartbeat(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    now = utcnow()
    current_user.last_seen_at = now
    session.add(current_user)
    session.commit()
    return {"status": "ok", "last_seen_at": now.isoformat()}


@router.get("/reset-password/validate/{token}", response_model=PasswordResetValidationOut)
def validate_password_reset_token(token: str, session: Session = Depends(get_session)):
    row = session.exec(
        select(PasswordResetToken).where(PasswordResetToken.token == token.strip())
    ).first()
    if not row:
        return PasswordResetValidationOut(valid=False, message="Password reset link not found.")
    if row.used_at is not None:
        return PasswordResetValidationOut(valid=False, message="This password reset link has already been used.")
    if row.expires_at < utcnow():
        return PasswordResetValidationOut(valid=False, message="This password reset link has expired.")

    user = session.get(User, row.user_id)
    if not user or not user.is_active:
        return PasswordResetValidationOut(valid=False, message="This account is unavailable or disabled.")

    return PasswordResetValidationOut(
        valid=True,
        display_name=user.display_name,
        email=user.email,
        expires_at=row.expires_at,
    )


@router.post("/reset-password", response_model=TokenResponse)
def confirm_password_reset(payload: PasswordResetConfirmRequest, session: Session = Depends(get_session)):
    row = session.exec(
        select(PasswordResetToken).where(PasswordResetToken.token == payload.token.strip())
    ).first()
    if not row:
        raise HTTPException(status_code=400, detail="Invalid password reset link")
    if row.used_at is not None:
        raise HTTPException(status_code=400, detail="This password reset link has already been used")
    if row.expires_at < utcnow():
        raise HTTPException(status_code=400, detail="This password reset link has expired")

    user = session.get(User, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=403, detail="Account is deactivated or unavailable")

    now = utcnow()
    user.password_hash = hash_password(payload.new_password)
    user.last_seen_at = now
    user.updated_at = now
    row.used_at = now
    session.add(user)
    session.add(row)
    session.commit()
    session.refresh(user)

    token = create_access_token(user.id)  # type: ignore[arg-type]
    return TokenResponse(access_token=token, user=_user_out(user))


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, session: Session = Depends(get_session)):
    """Send a self-service 1-hour password reset email when SMTP is configured.

    Always returns the same generic message to prevent email enumeration.
    """
    if not get_effective_smtp(session).configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email password reset is not enabled on this server.",
        )

    generic_msg = "If an account exists for that email, a password reset link has been sent."
    email = payload.email.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not user.is_active or user.id is None:
        return {"message": generic_msg}

    session.exec(
        delete(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),  # type: ignore[union-attr]
        )
    )
    now = utcnow()
    token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(hours=1)
    session.add(
        PasswordResetToken(
            token=token,
            user_id=user.id,
            expires_at=expires_at,
            created_at=now,
        )
    )
    session.commit()

    base = get_settings().app_base_url.rstrip("/")
    reset_url = f"{base}/reset-password?token={token}"
    send_password_reset_email(
        to_email=user.email,
        display_name=user.display_name,
        reset_url=reset_url,
        expires_at=expires_at,
        self_service=True,
        session=session,
    )
    return {"message": generic_msg}


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    """Stateless JWT logout ack (client discards token)."""
    return {"message": "Logged out"}

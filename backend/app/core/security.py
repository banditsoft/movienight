"""Password hashing, JWT helpers, and auth/group dependencies."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import Depends, Header, HTTPException, Query, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from jwt.exceptions import InvalidTokenError
from sqlmodel import Session, select

from app.core.config import get_settings
from app.core.database import get_session
from app.models import Group, GroupMember, User
from app.services.runtime_settings import get_session_expire_days, get_tokens_valid_after
from app.services.secrets import get_secret_key

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=True)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            password_hash.encode("utf-8"),
        )
    except ValueError:
        return False


def create_access_token(user_id: int, expires_minutes: Optional[int] = None) -> str:
    settings = get_settings()
    if expires_minutes is None:
        expires_minutes = get_session_expire_days() * 60 * 24
    expire_delta = timedelta(minutes=expires_minutes)
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": int(now.timestamp()),
        "exp": int((now + expire_delta).timestamp()),
    }
    return jwt.encode(payload, get_secret_key(), algorithm=settings.algorithm)


def decode_access_token_payload(token: str) -> Optional[dict]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, get_secret_key(), algorithms=[settings.algorithm])
        if payload.get("sub") is None:
            return None
        return payload
    except (InvalidTokenError, ValueError, TypeError):
        return None


def decode_access_token(token: str) -> Optional[int]:
    payload = decode_access_token_payload(token)
    if payload is None:
        return None
    try:
        return int(payload["sub"])
    except (ValueError, TypeError):
        return None


def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: Session = Depends(get_session),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    payload = decode_access_token_payload(token)
    if payload is None:
        raise credentials_exception

    valid_after = get_tokens_valid_after(session)
    if valid_after > 0:
        try:
            iat = int(payload.get("iat", 0))
        except (ValueError, TypeError):
            raise credentials_exception
        if iat < valid_after:
            raise credentials_exception

    try:
        user_id = int(payload["sub"])
    except (ValueError, TypeError):
        raise credentials_exception

    user = session.get(User, user_id)
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return current_user


@dataclass
class GroupContext:
    user: User
    group: Group
    membership: GroupMember

    @property
    def group_id(self) -> int:
        return self.group.id  # type: ignore[return-value]

    @property
    def is_group_admin(self) -> bool:
        return bool(self.user.is_admin or self.membership.is_admin)


def resolve_user_group_context(
    session: Session,
    user: User,
    group_id: Optional[int] = None,
) -> GroupContext:
    """Resolve and verify a user's active group membership."""
    if group_id is not None:
        group = session.get(Group, group_id)
        if not group:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Movie group not found",
                headers={"X-Error-Code": "group_not_found"},
            )
        membership = session.exec(
            select(GroupMember).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id == user.id,
            )
        ).first()
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this movie group",
                headers={"X-Error-Code": "not_a_group_member"},
            )
        return GroupContext(user=user, group=group, membership=membership)

    membership = session.exec(
        select(GroupMember)
        .where(GroupMember.user_id == user.id)
        .order_by(GroupMember.group_id.asc())
    ).first()
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You do not belong to any movie group",
            headers={"X-Error-Code": "no_groups"},
        )
    group = session.get(Group, membership.group_id)
    if not group:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Movie group not found",
            headers={"X-Error-Code": "group_not_found"},
        )
    return GroupContext(user=user, group=group, membership=membership)


def get_current_group_context(
    x_group_id: Optional[str] = Header(default=None, alias="X-Group-Id"),
    group_id: Optional[int] = Query(default=None),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
) -> GroupContext:
    """Resolve the active group from X-Group-Id header, group_id query param, or first group."""
    resolved_id: Optional[int] = group_id
    if resolved_id is None and x_group_id is not None and x_group_id.strip():
        try:
            resolved_id = int(x_group_id.strip())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid X-Group-Id header",
            )
    return resolve_user_group_context(session, current_user, resolved_id)


def require_group_admin(
    ctx: GroupContext = Depends(get_current_group_context),
) -> GroupContext:
    if not ctx.is_group_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Group admin privileges required",
        )
    return ctx

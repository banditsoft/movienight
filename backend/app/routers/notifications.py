"""In-app notifications and Web Push subscription endpoints."""
from typing import Dict

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlmodel import Session, delete, func, select

from app.core.database import get_session
from app.core.security import get_current_user
from app.models import Group, Notification, PushSubscription, User, utcnow
from app.schemas import (
    NotificationListResponse,
    NotificationOut,
    PushPublicKeyResponse,
    PushStatusResponse,
    PushSubscriptionCreateRequest,
    PushUnsubscribeRequest,
)
from app.services.helpers import user_to_brief
from app.services.notifications import send_web_push_to_users
from app.services.secrets import get_or_create_vapid_keys

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    unread_count = session.exec(
        select(func.count(Notification.id)).where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,  # noqa: E712
        )
    ).one()

    query = select(Notification).where(Notification.user_id == current_user.id)
    if unread_only:
        query = query.where(Notification.is_read == False)  # noqa: E712
    rows = session.exec(
        query.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)
    ).all()

    actor_ids = {r.actor_user_id for r in rows if r.actor_user_id is not None}
    actor_map: Dict[int, User] = {}
    if actor_ids:
        actors = session.exec(select(User).where(User.id.in_(actor_ids))).all()  # type: ignore[attr-defined]
        actor_map = {u.id: u for u in actors if u.id is not None}

    group_ids = {r.group_id for r in rows if r.group_id is not None}
    group_map: Dict[int, str] = {}
    if group_ids:
        groups = session.exec(select(Group).where(Group.id.in_(group_ids))).all()  # type: ignore[attr-defined]
        group_map = {g.id: g.name for g in groups if g.id is not None}

    items = [
        NotificationOut(
            id=r.id,  # type: ignore[arg-type]
            group_id=r.group_id,
            group_name=group_map.get(r.group_id) if r.group_id is not None else None,
            type=r.type,
            title=r.title,
            body=r.body,
            link=r.link,
            movie_id=r.movie_id,
            actor=user_to_brief(actor_map[r.actor_user_id]) if r.actor_user_id in actor_map else None,
            is_read=r.is_read,
            created_at=r.created_at,
        )
        for r in rows
    ]
    return NotificationListResponse(items=items, unread_count=int(unread_count or 0))


@router.post("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    notif = session.get(Notification, notification_id)
    if not notif or notif.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    if not notif.is_read:
        notif.is_read = True
        session.add(notif)
        session.commit()
    return {"ok": True}


@router.post("/read-all")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    rows = session.exec(
        select(Notification).where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,  # noqa: E712
        )
    ).all()
    for row in rows:
        row.is_read = True
        session.add(row)
    if rows:
        session.commit()
    return {"updated": len(rows)}


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_notifications(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    session.exec(delete(Notification).where(Notification.user_id == current_user.id))
    session.commit()


# --- Web Push (VAPID) ---

@router.get("/push/vapid-public-key", response_model=PushPublicKeyResponse)
def get_vapid_public_key(
    _current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    pub_key, priv_key = get_or_create_vapid_keys(session)
    if not pub_key or not priv_key:
        return PushPublicKeyResponse(configured=False, public_key=None)
    return PushPublicKeyResponse(configured=True, public_key=pub_key)


@router.get("/push/status", response_model=PushStatusResponse)
def get_push_status(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    pub_key, priv_key = get_or_create_vapid_keys(session)
    count = session.exec(
        select(func.count(PushSubscription.id)).where(PushSubscription.user_id == current_user.id)
    ).one()
    return PushStatusResponse(
        configured=bool(pub_key and priv_key),
        subscription_count=int(count or 0),
    )


@router.post("/push/subscribe", status_code=status.HTTP_201_CREATED)
def subscribe_push(
    payload: PushSubscriptionCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    pub_key, priv_key = get_or_create_vapid_keys(session)
    if not pub_key or not priv_key:
        raise HTTPException(
            status_code=503,
            detail="Web push notifications are not available on the server.",
        )

    user_agent = (request.headers.get("user-agent") or "")[:255] or None
    existing = session.exec(
        select(PushSubscription).where(PushSubscription.endpoint == payload.endpoint)
    ).first()
    if existing:
        existing.user_id = current_user.id  # type: ignore[assignment]
        existing.p256dh = payload.keys.p256dh
        existing.auth = payload.keys.auth
        existing.user_agent = user_agent
        session.add(existing)
    else:
        session.add(
            PushSubscription(
                user_id=current_user.id,  # type: ignore[arg-type]
                endpoint=payload.endpoint,
                p256dh=payload.keys.p256dh,
                auth=payload.keys.auth,
                user_agent=user_agent,
                created_at=utcnow(),
            )
        )
    session.commit()
    return {"ok": True}


@router.delete("/push/subscribe", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe_push(
    payload: PushUnsubscribeRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.exec(
        select(PushSubscription).where(
            PushSubscription.endpoint == payload.endpoint,
            PushSubscription.user_id == current_user.id,
        )
    ).first()
    if existing:
        session.delete(existing)
        session.commit()


@router.post("/push/test")
def test_push(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    pub_key, priv_key = get_or_create_vapid_keys(session)
    if not pub_key or not priv_key:
        raise HTTPException(
            status_code=503,
            detail="Web push notifications are not available on the server.",
        )
    if current_user.id is None:
        return {"sent": 0}
    sent = send_web_push_to_users(
        session,
        [current_user.id],
        title="Movie Night",
        body="Push notifications are working on this device!",
        url="/settings",
        tag="push-test",
    )
    return {"sent": sent}

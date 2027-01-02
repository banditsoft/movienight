"""In-app notification creation and optional Web Push (VAPID) delivery."""
import json
import logging
from typing import Iterable, List, Optional

from sqlmodel import Session, select

from app.models import Group, GroupMember, Movie, Notification, PushSubscription, Rating, User, UserSettings, utcnow
from app.services.runtime_settings import get_effective_vapid_subject
from app.services.secrets import get_or_create_vapid_keys

logger = logging.getLogger(__name__)


def _recipient_ids_for_pref(
    session: Session,
    *,
    group_id: int,
    actor_user_id: int,
    pref_field: str,
    default_enabled: bool,
    restrict_to_ids: Optional[set[int]] = None,
) -> List[int]:
    """Return active group member IDs (excluding actor) who have the given preference enabled."""
    member_user_ids = list(
        session.exec(
            select(GroupMember.user_id).where(GroupMember.group_id == group_id)
        ).all()
    )
    if not member_user_ids:
        return []

    users = session.exec(
        select(User).where(
            User.is_active == True,  # noqa: E712
            User.id.in_(member_user_ids),  # type: ignore[attr-defined]
        )
    ).all()
    if not users:
        return []

    settings_rows = session.exec(
        select(UserSettings).where(UserSettings.user_id.in_(member_user_ids))  # type: ignore[attr-defined]
    ).all()
    settings_map = {s.user_id: s for s in settings_rows}

    recipients: List[int] = []
    for user in users:
        uid = user.id
        if uid is None or uid == actor_user_id:
            continue
        if restrict_to_ids is not None and uid not in restrict_to_ids:
            continue
        user_settings = settings_map.get(uid)
        enabled = getattr(user_settings, pref_field, default_enabled) if user_settings else default_enabled
        if enabled:
            recipients.append(uid)
    return recipients


def send_web_push_to_users(
    session: Session,
    user_ids: Iterable[int],
    *,
    title: str,
    body: str,
    url: str,
    tag: str,
) -> int:
    """Send a Web Push notification to all stored subscriptions for the given users.

    Silently skips when VAPID keys or `pywebpush` are not configured, and prunes
    expired (404 / 410) subscriptions automatically.
    """
    _pub_key, priv_key = get_or_create_vapid_keys(session)
    if not priv_key:
        return 0

    id_list = list(set(user_ids))
    if not id_list:
        return 0

    try:
        from pywebpush import WebPushException, webpush  # type: ignore[import-untyped]
    except ImportError:
        logger.warning("VAPID keys are set, but pywebpush is not installed; skipping web push.")
        return 0

    subs = session.exec(
        select(PushSubscription).where(PushSubscription.user_id.in_(id_list))  # type: ignore[attr-defined]
    ).all()
    if not subs:
        return 0

    payload = json.dumps({
        "title": title,
        "body": body,
        "url": url,
        "tag": tag,
    })
    vapid_claims = {"sub": get_effective_vapid_subject(session)}
    sent = 0
    stale_subs: List[PushSubscription] = []

    for sub in subs:
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=priv_key,
                vapid_claims=vapid_claims,
            )
            sent += 1
        except WebPushException as exc:
            status_code = getattr(getattr(exc, "response", None), "status_code", None)
            if status_code in (404, 410):
                stale_subs.append(sub)
            else:
                logger.warning("Web push delivery failed (status=%s): %s", status_code, exc)
        except Exception as exc:  # pragma: no cover - defensive guard
            logger.warning("Unexpected web push error: %s", exc)

    if stale_subs:
        for sub in stale_subs:
            session.delete(sub)
        session.commit()

    return sent


def _dispatch(
    session: Session,
    *,
    group_id: Optional[int],
    recipient_ids: List[int],
    actor_user_id: int,
    movie_id: Optional[int],
    notif_type: str,
    title: str,
    body: str,
    link: str,
) -> int:
    if not recipient_ids:
        return 0

    now = utcnow()
    for uid in recipient_ids:
        session.add(
            Notification(
                user_id=uid,
                group_id=group_id,
                actor_user_id=actor_user_id,
                movie_id=movie_id,
                type=notif_type,
                title=title[:140],
                body=body[:280],
                link=link[:255],
                is_read=False,
                created_at=now,
            )
        )
    session.commit()

    tag_suffix = movie_id if movie_id is not None else (group_id or 0)
    send_web_push_to_users(
        session,
        recipient_ids,
        title=title,
        body=body,
        url=link,
        tag=f"{notif_type}-{tag_suffix}",
    )
    return len(recipient_ids)


def _format_title(base_title: str, group: Optional[Group]) -> str:
    if group and group.name.strip():
        return f"{group.name.strip()} · {base_title}"
    return base_title


def notify_new_movie(
    session: Session,
    actor: User,
    movie: Movie,
    group: Optional[Group] = None,
) -> int:
    """Notify group members with `notification_new_movies` enabled when a movie is added."""
    if actor.id is None or movie.id is None:
        return 0
    resolved_group = group or session.get(Group, movie.group_id)
    recipients = _recipient_ids_for_pref(
        session,
        group_id=movie.group_id,
        actor_user_id=actor.id,
        pref_field="notification_new_movies",
        default_enabled=True,
    )
    year_suffix = f" ({movie.release_year})" if movie.release_year else ""
    return _dispatch(
        session,
        group_id=movie.group_id,
        recipient_ids=recipients,
        actor_user_id=actor.id,
        movie_id=movie.id,
        notif_type="new_movie",
        title=_format_title("New movie added", resolved_group),
        body=f"{actor.display_name} added {movie.title}{year_suffix}",
        link=f"/movies/{movie.id}?group={movie.group_id}",
    )


def notify_new_rating(
    session: Session,
    actor: User,
    movie: Movie,
    group: Optional[Group] = None,
) -> int:
    """Notify group members who have rated this movie and enabled `notification_new_ratings`.

    Intentionally omits the numeric score so push previews never spoil blind ratings.
    """
    if actor.id is None or movie.id is None:
        return 0
    resolved_group = group or session.get(Group, movie.group_id)
    rated_user_ids = set(
        session.exec(
            select(Rating.user_id).where(Rating.movie_id == movie.id)
        ).all()
    )
    recipients = _recipient_ids_for_pref(
        session,
        group_id=movie.group_id,
        actor_user_id=actor.id,
        pref_field="notification_new_ratings",
        default_enabled=False,
        restrict_to_ids=rated_user_ids,
    )
    return _dispatch(
        session,
        group_id=movie.group_id,
        recipient_ids=recipients,
        actor_user_id=actor.id,
        movie_id=movie.id,
        notif_type="new_rating",
        title=_format_title("New rating", resolved_group),
        body=f"{actor.display_name} rated {movie.title}",
        link=f"/movies/{movie.id}?group={movie.group_id}",
    )


def notify_new_review(
    session: Session,
    actor: User,
    movie: Movie,
    group: Optional[Group] = None,
) -> int:
    """Notify group members with `notification_new_reviews` enabled when a review is posted."""
    if actor.id is None or movie.id is None:
        return 0
    resolved_group = group or session.get(Group, movie.group_id)
    recipients = _recipient_ids_for_pref(
        session,
        group_id=movie.group_id,
        actor_user_id=actor.id,
        pref_field="notification_new_reviews",
        default_enabled=False,
    )
    return _dispatch(
        session,
        group_id=movie.group_id,
        recipient_ids=recipients,
        actor_user_id=actor.id,
        movie_id=movie.id,
        notif_type="new_review",
        title=_format_title("New review", resolved_group),
        body=f"{actor.display_name} reviewed {movie.title}",
        link=f"/movies/{movie.id}?group={movie.group_id}",
    )


def notify_group_invite(
    session: Session,
    actor: User,
    recipient: User,
    group: Group,
    invite_token: str,
) -> int:
    """Notify an existing active user in-app (and via push) when invited to a new group."""
    if actor.id is None or recipient.id is None or group.id is None:
        return 0
    if actor.id == recipient.id or not recipient.is_active:
        return 0
    return _dispatch(
        session,
        group_id=group.id,
        recipient_ids=[recipient.id],
        actor_user_id=actor.id,
        movie_id=None,
        notif_type="group_invite",
        title="Group invitation",
        body=f"{actor.display_name} invited you to join {group.name}",
        link=f"/register?token={invite_token}",
    )

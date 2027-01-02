"""Members, profile activity, account updates, and settings endpoints."""
from collections import Counter, defaultdict
from datetime import timedelta
import json
import secrets
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, delete, select

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import (
    GroupContext,
    get_current_group_context,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.models import (
    Group,
    GroupMember,
    Invite,
    Movie,
    Notification,
    PasswordResetToken,
    PickerNomination,
    PickerRound,
    PushSubscription,
    Rating,
    Review,
    SkipLog,
    User,
    UserSettings,
    WatchStatus,
    utcnow,
)
from app.schemas import (
    ActivityMovieRef,
    ActivityRatingItem,
    ActivityReviewItem,
    ActivitySkipItem,
    ActivityWatchedItem,
    MemberAdminUpdateRequest,
    MemberOut,
    MemberProfileResponse,
    MemberRoleUpdateRequest,
    MemberStatusUpdateRequest,
    PasswordChangeRequest,
    PasswordResetLinkOut,
    ProfileUpdateRequest,
    ServerUserOut,
    UserGroupBadge,
    UserOut,
    UserSettingsOut,
    UserSettingsUpdateRequest,
)
from app.services.email import send_password_reset_email
from app.services.helpers import is_user_online
from app.services.runtime_settings import get_effective_smtp

router = APIRouter(tags=["Members & Profile"])


def _movie_ref(movie: Movie) -> ActivityMovieRef:
    return ActivityMovieRef(
        id=movie.id,  # type: ignore[arg-type]
        title=movie.title,
        release_year=movie.release_year,
        poster_url=movie.poster_url,
    )


def _member_out(
    user: User,
    viewer: User,
    is_group_admin: bool,
    added_counts: Counter,
    watched_counts: Counter,
    rating_counts: Counter,
    review_counts: Counter,
    skip_counts: Counter,
) -> MemberOut:
    uid = user.id  # type: ignore[assignment]
    return MemberOut(
        id=uid,
        display_name=user.display_name,
        email=user.email if (viewer.is_admin or viewer.id == uid) else None,
        avatar_color=user.avatar_color,
        is_admin=user.is_admin,
        is_group_admin=is_group_admin,
        is_active=user.is_active,
        is_online=is_user_online(user.last_seen_at),
        last_seen_at=user.last_seen_at,
        created_at=user.created_at,
        movies_added=added_counts.get(uid, 0),
        movies_watched=watched_counts.get(uid, 0),
        ratings_count=rating_counts.get(uid, 0),
        reviews_count=review_counts.get(uid, 0),
        skips_count=skip_counts.get(uid, 0),
    )


@router.get("/admin/users", response_model=List[ServerUserOut])
def list_all_server_users(
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Server Admin only: list every user account on the server with group memberships."""
    users = session.exec(select(User).order_by(User.display_name)).all()
    groups = session.exec(select(Group).order_by(Group.name)).all()
    group_map = {g.id: g for g in groups if g.id is not None}
    memberships = session.exec(select(GroupMember)).all()

    user_groups: Dict[int, List[UserGroupBadge]] = defaultdict(list)
    for m in memberships:
        grp = group_map.get(m.group_id)
        if grp and grp.id is not None:
            user_groups[m.user_id].append(
                UserGroupBadge(id=grp.id, name=grp.name, is_admin=m.is_admin)
            )
    for badges in user_groups.values():
        badges.sort(key=lambda b: b.name.lower())

    result = [
        ServerUserOut(
            id=u.id,  # type: ignore[arg-type]
            email=u.email,
            display_name=u.display_name,
            avatar_color=u.avatar_color,
            is_active=u.is_active,
            is_admin=u.is_admin,
            is_online=is_user_online(u.last_seen_at),
            last_seen_at=u.last_seen_at,
            created_at=u.created_at,
            groups=user_groups.get(u.id, []),  # type: ignore[arg-type]
        )
        for u in users
        if u.id is not None
    ]
    result.sort(key=lambda u: (not u.is_active, not u.is_online, u.display_name.lower()))
    return result


@router.get("/members", response_model=List[MemberOut])
def list_members(
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    memberships = session.exec(
        select(GroupMember).where(GroupMember.group_id == ctx.group_id)
    ).all()
    if not memberships:
        return []
    mem_by_uid: Dict[int, GroupMember] = {m.user_id: m for m in memberships}
    member_user_ids = list(mem_by_uid.keys())

    query = select(User).where(User.id.in_(member_user_ids)).order_by(User.display_name)  # type: ignore[attr-defined]
    if not ctx.user.is_admin:
        query = query.where(User.is_active == True)  # noqa: E712
    users = session.exec(query).all()

    group_movie_rows = session.exec(
        select(Movie.id, Movie.added_by_user_id).where(Movie.group_id == ctx.group_id)
    ).all()
    group_movie_ids = [row[0] for row in group_movie_rows if row[0] is not None]
    added = Counter(row[1] for row in group_movie_rows if row[1] is not None)

    watched: Counter = Counter()
    ratings: Counter = Counter()
    reviews: Counter = Counter()
    skips: Counter = Counter()
    if group_movie_ids:
        watched = Counter(
            session.exec(
                select(WatchStatus.user_id).where(WatchStatus.movie_id.in_(group_movie_ids))  # type: ignore[attr-defined]
            ).all()
        )
        ratings = Counter(
            session.exec(
                select(Rating.user_id).where(Rating.movie_id.in_(group_movie_ids))  # type: ignore[attr-defined]
            ).all()
        )
        reviews = Counter(
            session.exec(
                select(Review.user_id).where(Review.movie_id.in_(group_movie_ids))  # type: ignore[attr-defined]
            ).all()
        )
        skips = Counter(
            session.exec(
                select(SkipLog.user_id).where(SkipLog.movie_id.in_(group_movie_ids))  # type: ignore[attr-defined]
            ).all()
        )

    result = [
        _member_out(
            u,
            ctx.user,
            bool(mem_by_uid[u.id].is_admin) if u.id in mem_by_uid else False,
            added,
            watched,
            ratings,
            reviews,
            skips,
        )
        for u in users
    ]
    # Active & online members first, then alphabetical
    result.sort(key=lambda m: (not m.is_active, not m.is_online, m.display_name.lower()))
    return result


@router.get("/members/{user_id}", response_model=MemberProfileResponse)
def get_member_profile(
    user_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    target_mem = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == ctx.group_id,
            GroupMember.user_id == user_id,
        )
    ).first()
    target = session.get(User, user_id)
    if not target_mem or not target or (not target.is_active and not ctx.user.is_admin):
        raise HTTPException(status_code=404, detail="Member not found")

    group_movies = session.exec(select(Movie).where(Movie.group_id == ctx.group_id)).all()
    movie_map: Dict[int, Movie] = {m.id: m for m in group_movies if m.id is not None}
    group_movie_ids = list(movie_map.keys())

    watched_rows = []
    rating_rows = []
    review_rows = []
    skip_rows = []
    viewer_rated_movie_ids: set[int] = set()
    if group_movie_ids:
        watched_rows = list(
            session.exec(
                select(WatchStatus)
                .where(
                    WatchStatus.user_id == user_id,
                    WatchStatus.movie_id.in_(group_movie_ids),  # type: ignore[attr-defined]
                )
                .order_by(WatchStatus.watched_at.desc())
            ).all()
        )
        rating_rows = list(
            session.exec(
                select(Rating)
                .where(
                    Rating.user_id == user_id,
                    Rating.movie_id.in_(group_movie_ids),  # type: ignore[attr-defined]
                )
                .order_by(Rating.updated_at.desc())
            ).all()
        )
        review_rows = list(
            session.exec(
                select(Review)
                .where(
                    Review.user_id == user_id,
                    Review.movie_id.in_(group_movie_ids),  # type: ignore[attr-defined]
                )
                .order_by(Review.updated_at.desc())
            ).all()
        )
        skip_rows = list(
            session.exec(
                select(SkipLog)
                .where(
                    SkipLog.user_id == user_id,
                    SkipLog.movie_id.in_(group_movie_ids),  # type: ignore[attr-defined]
                )
                .order_by(SkipLog.skipped_at.desc())
            ).all()
        )
        viewer_rated_movie_ids = set(
            session.exec(
                select(Rating.movie_id).where(
                    Rating.user_id == ctx.user.id,
                    Rating.movie_id.in_(group_movie_ids),  # type: ignore[attr-defined]
                )
            ).all()
        )

    added_count = sum(1 for m in group_movies if m.added_by_user_id == user_id)

    member_out = MemberOut(
        id=target.id,  # type: ignore[arg-type]
        display_name=target.display_name,
        email=target.email if (ctx.user.is_admin or ctx.user.id == target.id) else None,
        avatar_color=target.avatar_color,
        is_admin=target.is_admin,
        is_group_admin=target_mem.is_admin,
        is_active=target.is_active,
        is_online=is_user_online(target.last_seen_at),
        last_seen_at=target.last_seen_at,
        created_at=target.created_at,
        movies_added=added_count,
        movies_watched=len(watched_rows),
        ratings_count=len(rating_rows),
        reviews_count=len(review_rows),
        skips_count=len(skip_rows),
    )

    is_self = ctx.user.id == target.id
    return MemberProfileResponse(
        member=member_out,
        watched=[
            ActivityWatchedItem(movie=_movie_ref(movie_map[w.movie_id]), watched_at=w.watched_at)
            for w in watched_rows
            if w.movie_id in movie_map
        ],
        ratings=[
            ActivityRatingItem(
                movie=_movie_ref(movie_map[r.movie_id]),
                rating_value=r.rating_value if (is_self or r.movie_id in viewer_rated_movie_ids) else None,
                blind_locked=not is_self and r.movie_id not in viewer_rated_movie_ids,
                updated_at=r.updated_at,
            )
            for r in rating_rows
            if r.movie_id in movie_map
        ],
        reviews=[
            ActivityReviewItem(
                id=rv.id,  # type: ignore[arg-type]
                movie=_movie_ref(movie_map[rv.movie_id]),
                review_text=rv.review_text,
                updated_at=rv.updated_at,
            )
            for rv in review_rows
            if rv.movie_id in movie_map
        ],
        skips=[
            ActivitySkipItem(
                id=sk.id,  # type: ignore[arg-type]
                movie=_movie_ref(movie_map[sk.movie_id]),
                reason=sk.reason,
                skipped_at=sk.skipped_at,
            )
            for sk in skip_rows
            if sk.movie_id in movie_map
        ],
    )


@router.put("/admin/users/{user_id}", response_model=UserOut)
@router.put("/members/{user_id}", response_model=UserOut)
def admin_update_member(
    user_id: int,
    payload: MemberAdminUpdateRequest,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")

    if payload.display_name is not None:
        cleaned_name = payload.display_name.strip()
        if not cleaned_name:
            raise HTTPException(status_code=422, detail="Display name cannot be empty")
        target.display_name = cleaned_name

    if payload.email is not None and payload.email != target.email:
        existing = session.exec(
            select(User).where(User.email == payload.email, User.id != user_id)
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="That email address is already in use")
        target.email = payload.email

    target.updated_at = utcnow()
    session.add(target)
    session.commit()
    session.refresh(target)
    return UserOut(
        id=target.id,  # type: ignore[arg-type]
        email=target.email,
        display_name=target.display_name,
        avatar_color=target.avatar_color,
        is_active=target.is_active,
        is_admin=target.is_admin,
        is_online=is_user_online(target.last_seen_at),
        last_seen_at=target.last_seen_at,
        created_at=target.created_at,
    )


@router.put("/admin/users/{user_id}/status", response_model=UserOut)
@router.put("/members/{user_id}/status", response_model=UserOut)
def set_member_status(
    user_id: int,
    payload: MemberStatusUpdateRequest,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")
    if target.id == admin.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="You cannot disable your own account")

    target.is_active = payload.is_active
    target.updated_at = utcnow()
    session.add(target)
    session.commit()
    session.refresh(target)
    return UserOut(
        id=target.id,  # type: ignore[arg-type]
        email=target.email,
        display_name=target.display_name,
        avatar_color=target.avatar_color,
        is_active=target.is_active,
        is_admin=target.is_admin,
        is_online=is_user_online(target.last_seen_at),
        last_seen_at=target.last_seen_at,
        created_at=target.created_at,
    )


@router.delete("/admin/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
@router.delete("/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(
    user_id: int,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")
    if target.id == admin.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")

    # Remove user-owned activity & personal records
    for model in (
        GroupMember,
        WatchStatus,
        Rating,
        Review,
        SkipLog,
        UserSettings,
        PasswordResetToken,
        Notification,
        PushSubscription,
        PickerNomination,
    ):
        session.exec(delete(model).where(model.user_id == user_id))

    # Nullify remaining references so placeholders render as "Deleted User"
    for grp in session.exec(select(Group).where(Group.created_by_user_id == user_id)).all():
        grp.created_by_user_id = None
        session.add(grp)

    for movie in session.exec(select(Movie).where(Movie.added_by_user_id == user_id)).all():
        movie.added_by_user_id = None
        session.add(movie)

    for invite in session.exec(select(Invite).where(Invite.invited_by_user_id == user_id)).all():
        invite.invited_by_user_id = None
        session.add(invite)
    for invite in session.exec(select(Invite).where(Invite.used_by_user_id == user_id)).all():
        invite.used_by_user_id = None
        session.add(invite)

    for notif in session.exec(select(Notification).where(Notification.actor_user_id == user_id)).all():
        notif.actor_user_id = None
        session.add(notif)

    for rnd in session.exec(select(PickerRound)).all():
        dirty = False
        if rnd.created_by_user_id == user_id:
            rnd.created_by_user_id = None
            dirty = True
        if rnd.winner_nominated_by_user_id == user_id:
            rnd.winner_nominated_by_user_id = None
            dirty = True
        if rnd.participants_json:
            try:
                participants = json.loads(rnd.participants_json)
                if isinstance(participants, list):
                    filtered = [p for p in participants if not (isinstance(p, dict) and p.get("user_id") == user_id)]
                    if len(filtered) != len(participants):
                        rnd.participants_json = json.dumps(filtered)
                        dirty = True
            except (json.JSONDecodeError, TypeError):
                pass
        if dirty:
            session.add(rnd)

    session.delete(target)
    session.commit()


@router.put("/admin/users/{user_id}/role", response_model=UserOut)
@router.put("/members/{user_id}/role", response_model=UserOut)
def set_member_role(
    user_id: int,
    payload: MemberRoleUpdateRequest,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")
    if target.id == admin.id and not payload.is_admin:
        raise HTTPException(status_code=400, detail="You cannot remove your own admin role")

    target.is_admin = payload.is_admin
    target.updated_at = utcnow()
    session.add(target)
    session.commit()
    session.refresh(target)
    return UserOut(
        id=target.id,  # type: ignore[arg-type]
        email=target.email,
        display_name=target.display_name,
        avatar_color=target.avatar_color,
        is_active=target.is_active,
        is_admin=target.is_admin,
        is_online=is_user_online(target.last_seen_at),
        last_seen_at=target.last_seen_at,
        created_at=target.created_at,
    )


@router.post("/admin/users/{user_id}/reset-password", response_model=PasswordResetLinkOut)
@router.post("/members/{user_id}/reset-password", response_model=PasswordResetLinkOut)
def admin_create_password_reset_link(
    user_id: int,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    target = session.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Member not found")

    # Remove any prior unused reset tokens for this user so only the newest link works
    session.exec(
        delete(PasswordResetToken).where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),  # type: ignore[union-attr]
        )
    )

    settings = get_settings()
    now = utcnow()
    token = secrets.token_urlsafe(32)
    expires_at = now + timedelta(hours=settings.password_reset_expire_hours)
    reset_row = PasswordResetToken(
        token=token,
        user_id=user_id,
        expires_at=expires_at,
        created_at=now,
    )
    session.add(reset_row)
    session.commit()

    base = settings.app_base_url.rstrip("/")
    reset_url = f"{base}/reset-password?token={token}"
    email_sent = False
    if target.email and get_effective_smtp(session).configured:
        email_sent, _ = send_password_reset_email(
            to_email=target.email,
            display_name=target.display_name,
            reset_url=reset_url,
            expires_at=expires_at,
            session=session,
        )

    return PasswordResetLinkOut(
        token=token,
        reset_url=reset_url,
        expires_at=expires_at,
        email_sent=email_sent,
    )


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if payload.display_name is not None:
        cleaned_name = payload.display_name.strip()
        if not cleaned_name:
            raise HTTPException(status_code=422, detail="Display name cannot be empty")
        current_user.display_name = cleaned_name
    if payload.email is not None and payload.email != current_user.email:
        if not payload.current_password or not verify_password(
            payload.current_password, current_user.password_hash
        ):
            raise HTTPException(
                status_code=400,
                detail="Current password is required and must be correct to change your email address",
            )
        existing = session.exec(
            select(User).where(User.email == payload.email, User.id != current_user.id)
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail="That email address is already in use")
        current_user.email = payload.email
        current_user.email_verified_at = None
    if payload.avatar_color is not None:
        current_user.avatar_color = payload.avatar_color
    current_user.updated_at = utcnow()

    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return UserOut(
        id=current_user.id,  # type: ignore[arg-type]
        email=current_user.email,
        display_name=current_user.display_name,
        avatar_color=current_user.avatar_color,
        is_active=current_user.is_active,
        is_admin=current_user.is_admin,
        is_online=is_user_online(current_user.last_seen_at),
        last_seen_at=current_user.last_seen_at,
        created_at=current_user.created_at,
    )


@router.put("/profile/password")
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.password_hash = hash_password(payload.new_password)
    current_user.updated_at = utcnow()
    session.add(current_user)
    session.commit()
    return {"message": "Password updated"}


@router.get("/profile/settings", response_model=UserSettingsOut)
def get_my_settings(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    settings = session.exec(
        select(UserSettings).where(UserSettings.user_id == current_user.id)
    ).first()
    if not settings:
        settings = UserSettings(user_id=current_user.id)  # type: ignore[arg-type]
        session.add(settings)
        session.commit()
        session.refresh(settings)
    return UserSettingsOut.model_validate(settings)


@router.put("/profile/settings", response_model=UserSettingsOut)
def update_my_settings(
    payload: UserSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    settings = session.exec(
        select(UserSettings).where(UserSettings.user_id == current_user.id)
    ).first()
    if not settings:
        settings = UserSettings(user_id=current_user.id)  # type: ignore[arg-type]

    if payload.notification_new_movies is not None:
        settings.notification_new_movies = payload.notification_new_movies
    if payload.notification_new_ratings is not None:
        settings.notification_new_ratings = payload.notification_new_ratings
    if payload.notification_new_reviews is not None:
        settings.notification_new_reviews = payload.notification_new_reviews
    settings.updated_at = utcnow()

    session.add(settings)
    session.commit()
    session.refresh(settings)
    return UserSettingsOut.model_validate(settings)

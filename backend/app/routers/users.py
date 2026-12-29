"""Members, profile activity, account updates, and settings endpoints."""
from collections import Counter
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.core.database import get_session
from app.core.security import get_current_user, hash_password, verify_password
from app.models import Movie, Rating, Review, SkipLog, User, UserSettings, WatchStatus, utcnow
from app.schemas import (
    ActivityMovieRef,
    ActivityRatingItem,
    ActivityReviewItem,
    ActivitySkipItem,
    ActivityWatchedItem,
    MemberOut,
    MemberProfileResponse,
    PasswordChangeRequest,
    ProfileUpdateRequest,
    UserOut,
    UserSettingsOut,
    UserSettingsUpdateRequest,
)
from app.services.helpers import is_user_online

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


@router.get("/members", response_model=List[MemberOut])
def list_members(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    users = session.exec(select(User).where(User.is_active == True).order_by(User.display_name)).all()  # noqa: E712
    added = Counter(session.exec(select(Movie.added_by_user_id)).all())
    watched = Counter(session.exec(select(WatchStatus.user_id)).all())
    ratings = Counter(session.exec(select(Rating.user_id)).all())
    reviews = Counter(session.exec(select(Review.user_id)).all())
    skips = Counter(session.exec(select(SkipLog.user_id)).all())

    result = [
        _member_out(u, current_user, added, watched, ratings, reviews, skips)
        for u in users
    ]
    # Online members first, then alphabetical
    result.sort(key=lambda m: (not m.is_online, m.display_name.lower()))
    return result


@router.get("/members/{user_id}", response_model=MemberProfileResponse)
def get_member_profile(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    target = session.get(User, user_id)
    if not target or not target.is_active:
        raise HTTPException(status_code=404, detail="Member not found")

    watched_rows = session.exec(
        select(WatchStatus).where(WatchStatus.user_id == user_id).order_by(WatchStatus.watched_at.desc())
    ).all()
    rating_rows = session.exec(
        select(Rating).where(Rating.user_id == user_id).order_by(Rating.updated_at.desc())
    ).all()
    review_rows = session.exec(
        select(Review).where(Review.user_id == user_id).order_by(Review.updated_at.desc())
    ).all()
    skip_rows = session.exec(
        select(SkipLog).where(SkipLog.user_id == user_id).order_by(SkipLog.skipped_at.desc())
    ).all()
    added_count = len(session.exec(select(Movie.id).where(Movie.added_by_user_id == user_id)).all())

    all_movie_ids = (
        {w.movie_id for w in watched_rows}
        | {r.movie_id for r in rating_rows}
        | {rv.movie_id for rv in review_rows}
        | {sk.movie_id for sk in skip_rows}
    )
    movie_map: Dict[int, Movie] = {}
    if all_movie_ids:
        movies = session.exec(select(Movie).where(Movie.id.in_(all_movie_ids))).all()  # type: ignore[attr-defined]
        movie_map = {m.id: m for m in movies if m.id is not None}

    # Respect blind-rating rule: viewer can only see another member's score
    # on movies the viewer has personally rated.
    viewer_rated_movie_ids = set(
        session.exec(
            select(Rating.movie_id).where(Rating.user_id == current_user.id)
        ).all()
    )

    member_out = MemberOut(
        id=target.id,  # type: ignore[arg-type]
        display_name=target.display_name,
        email=target.email if (current_user.is_admin or current_user.id == target.id) else None,
        avatar_color=target.avatar_color,
        is_admin=target.is_admin,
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

    is_self = current_user.id == target.id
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


@router.put("/profile", response_model=UserOut)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if payload.display_name is not None:
        current_user.display_name = payload.display_name.strip()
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

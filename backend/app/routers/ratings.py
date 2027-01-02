"""Rating endpoints (1-10 IMDb-style) with server-side blind-rating logic."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.core.database import get_session
from app.core.security import GroupContext, get_current_group_context
from app.models import Movie, Rating, User, WatchStatus, utcnow
from app.schemas import MovieRatingsResponse, RatingEntryOut, RatingUpsertRequest
from app.services.helpers import user_to_brief
from app.services.notifications import notify_new_rating

router = APIRouter(prefix="/movies/{movie_id}/ratings", tags=["Ratings"])


def _build_ratings_response(
    movie_id: int,
    current_user: User,
    session: Session,
) -> MovieRatingsResponse:
    rows = session.exec(
        select(Rating).where(Rating.movie_id == movie_id).order_by(Rating.updated_at.desc())
    ).all()
    user_ids = {r.user_id for r in rows}
    user_map = {}
    if user_ids:
        users = session.exec(select(User).where(User.id.in_(user_ids))).all()  # type: ignore[attr-defined]
        user_map = {u.id: u for u in users}

    viewer_rating_obj = next((r for r in rows if r.user_id == current_user.id), None)
    revealed = viewer_rating_obj is not None
    average_rating = (
        round(sum(r.rating_value for r in rows) / len(rows), 1)
        if revealed and rows
        else None
    )

    entries = []
    for r in rows:
        user = user_map.get(r.user_id)
        if not user:
            continue
        is_me = r.user_id == current_user.id
        entries.append(
            RatingEntryOut(
                user=user_to_brief(user),
                rating_value=r.rating_value if (revealed or is_me) else None,
                is_me=is_me,
                blind_locked=not revealed and not is_me,
                updated_at=r.updated_at,
            )
        )

    return MovieRatingsResponse(
        movie_id=movie_id,
        viewer_has_rated=revealed,
        viewer_rating=viewer_rating_obj.rating_value if viewer_rating_obj else None,
        ratings_revealed=revealed,
        rating_count=len(rows),
        average_rating=average_rating,
        ratings=entries,
    )


@router.get("", response_model=MovieRatingsResponse)
def get_movie_ratings(
    movie_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")
    return _build_ratings_response(movie_id, ctx.user, session)


@router.put("", response_model=MovieRatingsResponse)
def upsert_rating(
    movie_id: int,
    payload: RatingUpsertRequest,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")

    now = utcnow()
    existing = session.exec(
        select(Rating).where(Rating.movie_id == movie_id, Rating.user_id == ctx.user.id)
    ).first()
    is_new_rating = existing is None
    if existing:
        existing.rating_value = payload.rating_value
        existing.updated_at = now
        session.add(existing)
    else:
        session.add(
            Rating(
                user_id=ctx.user.id,  # type: ignore[arg-type]
                movie_id=movie_id,
                rating_value=payload.rating_value,
                created_at=now,
                updated_at=now,
            )
        )

    if payload.mark_watched:
        watched = session.exec(
            select(WatchStatus).where(
                WatchStatus.movie_id == movie_id,
                WatchStatus.user_id == ctx.user.id,
            )
        ).first()
        if not watched:
            session.add(
                WatchStatus(
                    user_id=ctx.user.id,  # type: ignore[arg-type]
                    movie_id=movie_id,
                    watched_at=now,
                )
            )

    session.commit()
    if is_new_rating:
        notify_new_rating(session, ctx.user, movie, ctx.group)
    return _build_ratings_response(movie_id, ctx.user, session)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_rating(
    movie_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")
    existing = session.exec(
        select(Rating).where(Rating.movie_id == movie_id, Rating.user_id == ctx.user.id)
    ).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Rating not found")
    session.delete(existing)
    session.commit()

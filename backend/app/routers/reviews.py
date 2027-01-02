"""Short review endpoints (max 140 characters, one per user per movie)."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.core.database import get_session
from app.core.security import GroupContext, get_current_group_context
from app.models import Movie, Review, User, utcnow
from app.schemas import ReviewCreateRequest, ReviewOut
from app.services.helpers import user_to_brief
from app.services.notifications import notify_new_review

router = APIRouter(tags=["Reviews"])


def _review_out(review: Review, user: User, viewer_id: int) -> ReviewOut:
    return ReviewOut(
        id=review.id,  # type: ignore[arg-type]
        movie_id=review.movie_id,
        user=user_to_brief(user),
        review_text=review.review_text,
        is_me=review.user_id == viewer_id,
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


@router.get("/movies/{movie_id}/reviews", response_model=List[ReviewOut])
def list_movie_reviews(
    movie_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")

    reviews = session.exec(
        select(Review).where(Review.movie_id == movie_id).order_by(Review.updated_at.desc())
    ).all()
    if not reviews:
        return []
    user_ids = {r.user_id for r in reviews}
    users = session.exec(select(User).where(User.id.in_(user_ids))).all()  # type: ignore[attr-defined]
    user_map = {u.id: u for u in users}
    return [
        _review_out(r, user_map[r.user_id], ctx.user.id)  # type: ignore[arg-type]
        for r in reviews
        if r.user_id in user_map
    ]


@router.post("/movies/{movie_id}/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    movie_id: int,
    payload: ReviewCreateRequest,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")

    existing = session.exec(
        select(Review).where(Review.movie_id == movie_id, Review.user_id == ctx.user.id)
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="You have already reviewed this movie")

    now = utcnow()
    review = Review(
        user_id=ctx.user.id,  # type: ignore[arg-type]
        movie_id=movie_id,
        review_text=payload.review_text,
        created_at=now,
        updated_at=now,
    )
    session.add(review)
    session.commit()
    session.refresh(review)
    notify_new_review(session, ctx.user, movie, ctx.group)
    return _review_out(review, ctx.user, ctx.user.id)  # type: ignore[arg-type]


@router.put("/reviews/{review_id}", response_model=ReviewOut)
def update_review(
    review_id: int,
    payload: ReviewCreateRequest,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    review = session.get(Review, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    movie = session.get(Movie, review.movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Review not found")
    if review.user_id != ctx.user.id:
        raise HTTPException(status_code=403, detail="You can only edit your own reviews")

    review.review_text = payload.review_text
    review.updated_at = utcnow()
    session.add(review)
    session.commit()
    session.refresh(review)
    return _review_out(review, ctx.user, ctx.user.id)  # type: ignore[arg-type]


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    review = session.get(Review, review_id)
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")
    movie = session.get(Movie, review.movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Review not found")
    if review.user_id != ctx.user.id and not ctx.is_group_admin:
        raise HTTPException(status_code=403, detail="Not permitted to delete this review")

    session.delete(review)
    session.commit()

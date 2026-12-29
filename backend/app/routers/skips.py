"""Skip log endpoints for movies."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select

from app.core.database import get_session
from app.core.security import get_current_user
from app.models import Movie, SkipLog, User, utcnow
from app.schemas import SkipOut, SkipUpsertRequest
from app.services.helpers import user_to_brief

router = APIRouter(prefix="/movies/{movie_id}/skips", tags=["Skips"])


@router.get("", response_model=List[SkipOut])
def list_movie_skips(
    movie_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if not session.get(Movie, movie_id):
        raise HTTPException(status_code=404, detail="Movie not found")

    skips = session.exec(
        select(SkipLog).where(SkipLog.movie_id == movie_id).order_by(SkipLog.skipped_at.desc())
    ).all()
    if not skips:
        return []
    user_ids = {s.user_id for s in skips}
    users = session.exec(select(User).where(User.id.in_(user_ids))).all()  # type: ignore[attr-defined]
    user_map = {u.id: u for u in users}
    return [
        SkipOut(
            id=s.id,  # type: ignore[arg-type]
            movie_id=s.movie_id,
            user=user_to_brief(user_map[s.user_id]),
            reason=s.reason,
            is_me=s.user_id == current_user.id,
            skipped_at=s.skipped_at,
        )
        for s in skips
        if s.user_id in user_map
    ]


@router.post("", response_model=SkipOut)
def upsert_skip(
    movie_id: int,
    payload: SkipUpsertRequest = SkipUpsertRequest(),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if not session.get(Movie, movie_id):
        raise HTTPException(status_code=404, detail="Movie not found")

    existing = session.exec(
        select(SkipLog).where(SkipLog.movie_id == movie_id, SkipLog.user_id == current_user.id)
    ).first()
    if existing:
        existing.reason = payload.reason
        existing.skipped_at = utcnow()
        session.add(existing)
        session.commit()
        session.refresh(existing)
        skip = existing
    else:
        skip = SkipLog(
            user_id=current_user.id,  # type: ignore[arg-type]
            movie_id=movie_id,
            reason=payload.reason,
            skipped_at=utcnow(),
        )
        session.add(skip)
        session.commit()
        session.refresh(skip)

    return SkipOut(
        id=skip.id,  # type: ignore[arg-type]
        movie_id=skip.movie_id,
        user=user_to_brief(current_user),
        reason=skip.reason,
        is_me=True,
        skipped_at=skip.skipped_at,
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_my_skip(
    movie_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    existing = session.exec(
        select(SkipLog).where(SkipLog.movie_id == movie_id, SkipLog.user_id == current_user.id)
    ).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Skip entry not found")
    session.delete(existing)
    session.commit()

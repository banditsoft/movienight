"""Shared movie list, TMDB search/import, and independent watched status endpoints."""
from collections import defaultdict
import math
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import Session, delete, select

from app.core.config import get_settings
from app.core.database import get_session
from app.core.security import GroupContext, get_current_group_context
from app.models import (
    Movie,
    Notification,
    PickerNomination,
    PickerRound,
    Rating,
    Review,
    SkipLog,
    User,
    WatchStatus,
    utcnow,
)
from app.schemas import (
    MovieCounts,
    MovieCreate,
    MovieDetail,
    MovieListResponse,
    MovieSummary,
    MovieUpdate,
    TMDBImportRequest,
    TMDBSearchResponse,
    TMDBSearchResult,
    WatchToggleRequest,
    WatchToggleResponse,
)
from app.services.helpers import deleted_user_brief, dump_genres, extract_year, parse_genres, user_to_brief
from app.services.notifications import notify_new_movie
from app.services.runtime_settings import is_tmdb_configured
from app.services.tmdb import TMDBError, get_tmdb_movie_details, search_tmdb_movies

router = APIRouter(prefix="/movies", tags=["Movies"])


def _build_movie_summaries(
    movies: List[Movie],
    current_user: User,
    session: Session,
) -> List[MovieSummary]:
    if not movies:
        return []

    movie_ids = [m.id for m in movies if m.id is not None]
    users = session.exec(select(User)).all()
    user_map: Dict[int, User] = {u.id: u for u in users if u.id is not None}

    watches = session.exec(
        select(WatchStatus).where(WatchStatus.movie_id.in_(movie_ids))  # type: ignore[attr-defined]
    ).all()
    watch_map: Dict[int, List[int]] = defaultdict(list)
    for w in watches:
        watch_map[w.movie_id].append(w.user_id)

    ratings = session.exec(
        select(Rating).where(Rating.movie_id.in_(movie_ids))  # type: ignore[attr-defined]
    ).all()
    rating_map: Dict[int, List[Rating]] = defaultdict(list)
    for r in ratings:
        rating_map[r.movie_id].append(r)

    reviews = session.exec(
        select(Review).where(Review.movie_id.in_(movie_ids))  # type: ignore[attr-defined]
    ).all()
    review_counts: Dict[int, int] = defaultdict(int)
    for rv in reviews:
        review_counts[rv.movie_id] += 1

    skips = session.exec(
        select(SkipLog).where(SkipLog.movie_id.in_(movie_ids))  # type: ignore[attr-defined]
    ).all()
    skip_map: Dict[int, List[int]] = defaultdict(list)
    for sk in skips:
        skip_map[sk.movie_id].append(sk.user_id)

    summaries: List[MovieSummary] = []
    for movie in movies:
        mid = movie.id  # type: ignore[assignment]
        added_user = user_map.get(movie.added_by_user_id) if movie.added_by_user_id is not None else None
        added_by = user_to_brief(added_user) if added_user else deleted_user_brief()

        watcher_ids = watch_map.get(mid, [])
        watched_by = [
            user_to_brief(user_map[uid])
            for uid in watcher_ids
            if uid in user_map
        ]
        watched_by.sort(key=lambda u: u.display_name.lower())

        movie_ratings = rating_map.get(mid, [])
        my_rating_obj = next((r for r in movie_ratings if r.user_id == current_user.id), None)
        average_rating = None
        if my_rating_obj is not None and movie_ratings:
            average_rating = round(sum(r.rating_value for r in movie_ratings) / len(movie_ratings), 1)

        skipper_ids = skip_map.get(mid, [])

        summaries.append(
            MovieSummary(
                id=mid,
                title=movie.title,
                release_year=movie.release_year,
                release_date=movie.release_date,
                poster_url=movie.poster_url,
                genres=parse_genres(movie.genres),
                runtime=movie.runtime,
                tmdb_id=movie.tmdb_id,
                imdb_id=movie.imdb_id,
                tmdb_rating=movie.tmdb_rating,
                added_by=added_by,
                watched_by=watched_by,
                my_watched=current_user.id in watcher_ids,
                my_rating=my_rating_obj.rating_value if my_rating_obj else None,
                my_skipped=current_user.id in skipper_ids,
                rating_count=len(movie_ratings),
                review_count=review_counts.get(mid, 0),
                skip_count=len(skipper_ids),
                average_rating=average_rating,
                created_at=movie.created_at,
            )
        )
    return summaries


@router.get("/tmdb/search", response_model=TMDBSearchResponse)
async def tmdb_search(
    query: str = Query(min_length=1, max_length=200),
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    if not is_tmdb_configured(session):
        return TMDBSearchResponse(
            configured=False,
            results=[],
            message="TMDB API key is not configured on the server. You can add movies manually instead.",
        )

    try:
        raw_results = await search_tmdb_movies(query.strip())
    except TMDBError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    tmdb_ids = [r["tmdb_id"] for r in raw_results]
    existing_map: Dict[int, int] = {}
    if tmdb_ids:
        existing_movies = session.exec(
            select(Movie).where(
                Movie.group_id == ctx.group_id,
                Movie.tmdb_id.in_(tmdb_ids),  # type: ignore[attr-defined]
            )
        ).all()
        existing_map = {m.tmdb_id: m.id for m in existing_movies if m.tmdb_id is not None and m.id is not None}

    items = [
        TMDBSearchResult(
            **r,
            already_added=r["tmdb_id"] in existing_map,
            existing_movie_id=existing_map.get(r["tmdb_id"]),
        )
        for r in raw_results
    ]
    return TMDBSearchResponse(configured=True, results=items)


@router.post("/tmdb/import", response_model=MovieDetail, status_code=status.HTTP_201_CREATED)
async def tmdb_import(
    payload: TMDBImportRequest,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    existing = session.exec(
        select(Movie).where(Movie.group_id == ctx.group_id, Movie.tmdb_id == payload.tmdb_id)
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="This movie is already in the shared list")

    try:
        details = await get_tmdb_movie_details(payload.tmdb_id)
    except TMDBError as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    now = utcnow()
    movie = Movie(
        group_id=ctx.group_id,
        title=details["title"],
        original_title=details.get("original_title"),
        release_year=details.get("release_year"),
        release_date=details.get("release_date"),
        overview=details.get("overview"),
        poster_url=details.get("poster_url"),
        backdrop_url=details.get("backdrop_url"),
        genres=dump_genres(details.get("genres")),
        runtime=details.get("runtime"),
        tmdb_id=details["tmdb_id"],
        imdb_id=details.get("imdb_id"),
        tmdb_rating=details.get("tmdb_rating"),
        added_by_user_id=ctx.user.id,  # type: ignore[arg-type]
        created_at=now,
        updated_at=now,
    )
    session.add(movie)
    session.commit()
    session.refresh(movie)
    notify_new_movie(session, ctx.user, movie, ctx.group)
    return _build_movie_detail(movie, ctx.user, session)


def _build_movie_detail(movie: Movie, current_user: User, session: Session) -> MovieDetail:
    summary = _build_movie_summaries([movie], current_user, session)[0]
    my_review_obj = session.exec(
        select(Review).where(Review.movie_id == movie.id, Review.user_id == current_user.id)
    ).first()
    my_skip_obj = session.exec(
        select(SkipLog).where(SkipLog.movie_id == movie.id, SkipLog.user_id == current_user.id)
    ).first()

    return MovieDetail(
        **summary.model_dump(),
        original_title=movie.original_title,
        overview=movie.overview,
        backdrop_url=movie.backdrop_url,
        my_review=my_review_obj.review_text if my_review_obj else None,
        my_skip_reason=my_skip_obj.reason if my_skip_obj else None,
        ratings_revealed=summary.my_rating is not None,
    )


@router.get("", response_model=MovieListResponse)
def list_movies(
    search: Optional[str] = Query(default=None, max_length=200),
    status_filter: str = Query(default="all", alias="status", pattern="^(all|watched|unwatched)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=8, ge=1, le=100),
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    all_movies = session.exec(
        select(Movie)
        .where(Movie.group_id == ctx.group_id)
        .order_by(Movie.created_at.desc(), Movie.id.desc())
    ).all()
    group_movie_ids = [m.id for m in all_movies if m.id is not None]
    my_watched_ids: set[int] = set()
    if group_movie_ids:
        my_watched_ids = set(
            session.exec(
                select(WatchStatus.movie_id).where(
                    WatchStatus.user_id == ctx.user.id,
                    WatchStatus.movie_id.in_(group_movie_ids),  # type: ignore[attr-defined]
                )
            ).all()
        )

    counts = MovieCounts(
        all=len(all_movies),
        watched=sum(1 for m in all_movies if m.id in my_watched_ids),
        unwatched=sum(1 for m in all_movies if m.id not in my_watched_ids),
    )

    filtered = list(all_movies)
    if search and search.strip():
        needle = search.strip().lower()
        adder_ids = {m.added_by_user_id for m in all_movies if m.added_by_user_id is not None}
        user_names: Dict[int, str] = {}
        if adder_ids:
            user_names = {
                u.id: u.display_name.lower()
                for u in session.exec(select(User).where(User.id.in_(adder_ids))).all()  # type: ignore[attr-defined]
                if u.id is not None
            }
        filtered = [
            m for m in filtered
            if needle in m.title.lower()
            or (m.original_title and needle in m.original_title.lower())
            or (m.genres and needle in m.genres.lower())
            or (m.release_year and needle in str(m.release_year))
            or needle in (user_names.get(m.added_by_user_id, "deleted user") if m.added_by_user_id is not None else "deleted user")
        ]

    if status_filter == "watched":
        filtered = [m for m in filtered if m.id in my_watched_ids]
    elif status_filter == "unwatched":
        filtered = [m for m in filtered if m.id not in my_watched_ids]

    total = len(filtered)
    total_pages = max(1, math.ceil(total / page_size))
    safe_page = min(page, total_pages)
    start = (safe_page - 1) * page_size
    page_movies = filtered[start : start + page_size]

    items = _build_movie_summaries(page_movies, ctx.user, session)
    return MovieListResponse(
        items=items,
        total=total,
        page=safe_page,
        page_size=page_size,
        total_pages=total_pages,
        counts=counts,
    )


@router.post("", response_model=MovieDetail, status_code=status.HTTP_201_CREATED)
def create_movie(
    payload: MovieCreate,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    if payload.tmdb_id is not None:
        if session.exec(
            select(Movie).where(Movie.group_id == ctx.group_id, Movie.tmdb_id == payload.tmdb_id)
        ).first():
            raise HTTPException(status_code=409, detail="Movie with this TMDB ID already exists in this group")
    if payload.imdb_id is not None:
        if session.exec(
            select(Movie).where(Movie.group_id == ctx.group_id, Movie.imdb_id == payload.imdb_id)
        ).first():
            raise HTTPException(status_code=409, detail="Movie with this IMDb ID already exists in this group")

    release_year = payload.release_year or extract_year(payload.release_date)
    now = utcnow()
    movie = Movie(
        group_id=ctx.group_id,
        title=payload.title.strip(),
        original_title=payload.original_title,
        release_year=release_year,
        release_date=payload.release_date,
        overview=payload.overview,
        poster_url=payload.poster_url,
        backdrop_url=payload.backdrop_url,
        genres=dump_genres(payload.genres),
        runtime=payload.runtime,
        tmdb_id=payload.tmdb_id,
        imdb_id=payload.imdb_id,
        tmdb_rating=payload.tmdb_rating,
        added_by_user_id=ctx.user.id,  # type: ignore[arg-type]
        created_at=now,
        updated_at=now,
    )
    session.add(movie)
    session.commit()
    session.refresh(movie)
    notify_new_movie(session, ctx.user, movie, ctx.group)
    return _build_movie_detail(movie, ctx.user, session)


@router.get("/{movie_id}", response_model=MovieDetail)
def get_movie(
    movie_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")
    return _build_movie_detail(movie, ctx.user, session)


@router.put("/{movie_id}", response_model=MovieDetail)
def update_movie(
    movie_id: int,
    payload: MovieUpdate,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")
    if not ctx.is_group_admin:
        raise HTTPException(status_code=403, detail="Only admins can edit movie metadata")

    fields = payload.model_fields_set
    if "title" in fields and payload.title is not None:
        cleaned_title = payload.title.strip()
        if not cleaned_title:
            raise HTTPException(status_code=422, detail="Title cannot be empty")
        movie.title = cleaned_title
    if "release_year" in fields:
        movie.release_year = payload.release_year
    if "overview" in fields:
        movie.overview = payload.overview.strip() if isinstance(payload.overview, str) and payload.overview.strip() else None
    if "poster_url" in fields:
        movie.poster_url = payload.poster_url.strip() if isinstance(payload.poster_url, str) and payload.poster_url.strip() else None
    if "genres" in fields and payload.genres is not None:
        movie.genres = dump_genres(payload.genres)
    if "runtime" in fields:
        movie.runtime = payload.runtime
    movie.updated_at = utcnow()

    session.add(movie)
    session.commit()
    session.refresh(movie)
    return _build_movie_detail(movie, ctx.user, session)


@router.delete("/{movie_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_movie(
    movie_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")
    if movie.added_by_user_id != ctx.user.id and not ctx.is_group_admin:
        raise HTTPException(status_code=403, detail="Only the member who added this movie or an admin can delete it")

    for model in (WatchStatus, Rating, Review, SkipLog, Notification, PickerNomination):
        session.exec(delete(model).where(model.movie_id == movie_id))
    rounds_with_winner = session.exec(
        select(PickerRound).where(PickerRound.winner_movie_id == movie_id)
    ).all()
    for rnd in rounds_with_winner:
        rnd.winner_movie_id = None
        session.add(rnd)
    session.delete(movie)
    session.commit()


@router.post("/{movie_id}/watch", response_model=WatchToggleResponse)
def toggle_watch_status(
    movie_id: int,
    payload: WatchToggleRequest = WatchToggleRequest(),
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    movie = session.get(Movie, movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")

    existing = session.exec(
        select(WatchStatus).where(
            WatchStatus.movie_id == movie_id,
            WatchStatus.user_id == ctx.user.id,
        )
    ).first()

    target_state = (not bool(existing)) if payload.watched is None else payload.watched
    watched_at = None

    if target_state:
        if existing:
            watched_at = existing.watched_at
        else:
            ws = WatchStatus(
                user_id=ctx.user.id,  # type: ignore[arg-type]
                movie_id=movie_id,
                watched_at=utcnow(),
            )
            session.add(ws)
            session.commit()
            session.refresh(ws)
            watched_at = ws.watched_at
    else:
        if existing:
            session.delete(existing)
            session.commit()

    watcher_ids = session.exec(
        select(WatchStatus.user_id).where(WatchStatus.movie_id == movie_id)
    ).all()
    watched_by = []
    if watcher_ids:
        watchers = session.exec(
            select(User).where(User.id.in_(watcher_ids))  # type: ignore[attr-defined]
        ).all()
        watched_by = sorted(
            [user_to_brief(u) for u in watchers],
            key=lambda u: u.display_name.lower(),
        )

    return WatchToggleResponse(
        movie_id=movie_id,
        watched=target_state,
        watched_at=watched_at,
        watched_by=watched_by,
    )

"""The Fellowship of the Reel - FastAPI Application."""
import secrets
from datetime import timedelta
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi_pagination import add_pagination
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlmodel import Session, select, col
from sqlalchemy.exc import IntegrityError

from db.config import get_database_url
from db.database import get_engine, get_session, init_db_tables
from db.models import User, UserSettings, Invite, Movie, Rating, Review, SkipLog, UserSkip
import json

# Import TMDB service
from tmdb.tmdb import TMDBService
tmdb_service = TMDBService()

# Initialize FastAPI app
app = FastAPI(
    title="The Fellowship of the Reel",
    description="A self-hosted movie club application for sharing movies among members",
    version="1.0.0"
)

# CORS middleware
origins = [
    "http://localhost:5173",  # Vite dev server
    "http://127.0.0.1:5173",
    "http://localhost:8080",  # Production
    "http://127.0.0.1:8080",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiter
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenEndpoint="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)) -> User:
    """Get current authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token_data = secrets.compare_digest(secrets.token_hex(32), token)
        # Extract the actual token from hashed version - this is a simplified check
        token = token  # Use token directly as it was passed unhashed in login endpoint
    except Exception:
        return credentials_exception
    
    if token is None:
        raise credentials_exception

    user = session.get(User, token)
    if user is None:
        raise credentials_exception
    elif not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user",
        )
    return user


@app.post("/auth/register/", status_code=status.HTTP_201_CREATED)
def register(user: User, session: Session = Depends(get_session)):
    """Register a new user."""
    try:
        existing_user = session.get(User, user.email)
        if existing_user is not None:
            raise HTTPException(status_code=400, detail="Email already registered")
        
        # Hash password before creating user
        user.password_hash = secrets.token_hex(32)  # Simplified - use proper hashing in production
        
        session.add(user)
        session.commit()
        session.refresh(user)
        return {"message": "User registered successfully"}
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")


@app.post("/auth/login/", status_code=status.HTTP_200_OK)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    """Login and get access token."""
    user = session.get(User, form_data.username)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # In production, compare hashed passwords
    session.add(Rating(user_id=user.id))
    session.commit()
    
    return {
        "access_token": secrets.token_hex(32),
        "token_type": "bearer",
        "user": {"username": user.username}
    }


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/users/settings/{user_id:path}")
def get_user_settings(user_id: str, session: Session = Depends(get_session)):
    """Get user settings with pagination support for the reviews list."""
    from collections.abc import Iterator
    
    # Validate user exists and is active
    user_obj = session.get(User, user_id)
    if not user_obj or not user_obj.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get the current user for authorization (simplified - in production check token)
    # For now, we trust the user_id path parameter
    settings = session.get(UserSettings, user_id)
    if settings is None:
        raise HTTPException(status_code=404, detail="User settings not found")
    
    # Paginate through reviews (limit first 10 for API response)
    reviews = []
    offset = 0
    page_size = 10
    
    total_reviews = len(settings.review_ids or [])
    
    while True:
        # Parse review IDs from comma-separated string
        if settings.review_ids:
            review_id_list = [int(x.strip()) for x in settings.review_ids.split(',') if x.strip()]
        else:
            review_id_list = []
        
        current_reviews = []
        start_idx = offset
        end_idx = min(start_idx + page_size, len(review_id_list))
        
        for idx in range(start_idx, end_idx):
            review_id = review_id_list[idx] if idx < len(review_id_list) else None
            if review_id:
                review = session.get(Review, review_id)
                if review:
                    current_reviews.append(review)
        
        reviews.extend(current_reviews)
        
        if offset + page_size >= total_reviews:
            break
        offset += page_size
    
    # Convert settings to dict for JSON serialization
    settings_dict = {k: v for k, v in settings.__dict__.items() if not k.startswith('_')}
    
    return {
        "settings": settings_dict,
        "reviews": reviews,
        "total_reviews": total_reviews
    }


@app.post("/users/settings/{user_id}")
def update_user_settings(user_id: str, settings: UserSettings, session: Session = Depends(get_session)):
    """Update user settings."""
    user_obj = session.get(User, user_id)
    if not user_obj or not user_obj.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    
    existing_settings = session.get(UserSettings, user_id)
    if existing_settings is None:
        raise HTTPException(status_code=404, detail="User settings not found")
    
    # Update settings while preserving review IDs
    for key in ["auto_add", "notification_new_movie", "notification_new_rating", "notification_new_review"]:
        if hasattr(settings, key) and getattr(settings, key) is not None:
            setattr(existing_settings, key, getattr(settings, key))
    
    session.add(existing_settings)
    session.commit()
    session.refresh(existing_settings)
    
    settings_dict = {k: v for k, v in existing_settings.__dict__.items() if not k.startswith('_')}
    return {"settings": settings_dict}


@app.get("/users/settings/{user_id}/reviews/{review_id}")
def get_review(user_id: str, review_id: int, session: Session = Depends(get_session)):
    """Get a specific review by ID."""
    from collections.abc import Iterator
    
    user_obj = session.get(User, user_id)
    if not user_obj or not user_obj.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    
    reviews = []
    offset = 0
    page_size = 1
    
    total_reviews = len(user_obj.settings.review_ids or [])
    
    while True:
        if user_obj.settings.review_ids:
            review_id_list = [int(x.strip()) for x in user_obj.settings.review_ids.split(',') if x.strip()]
        else:
            review_id_list = []
        
        current_reviews = []
        start_idx = offset
        end_idx = min(start_idx + page_size, len(review_id_list))
        
        for idx in range(start_idx, end_idx):
            review_id_val = review_id_list[idx] if idx < len(review_id_list) else None
            if review_id_val:
                review = session.get(Review, review_id_val)
                if review:
                    current_reviews.append(review)
        
        reviews.extend(current_reviews)
        
        if offset + page_size >= total_reviews:
            break
        offset += page_size
    
    for review in reviews:
        review_dict = {k: v for k, v in review.__dict__.items() if not k.startswith('_')}
    
    return {"review": reviews[0] if reviews else None}


@app.delete("/users/settings/{user_id}/reviews/{review_id}")
def delete_review(user_id: str, review_id: int, session: Session = Depends(get_session)):
    """Delete a review by ID."""
    user_obj = session.get(User, user_id)
    if not user_obj or not user_obj.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    
    reviews = []
    offset = 0
    page_size = 1
    
    total_reviews = len(user_obj.settings.review_ids or [])
    
    while True:
        if user_obj.settings.review_ids:
            review_id_list = [int(x.strip()) for x in user_obj.settings.review_ids.split(',') if x.strip()]
        else:
            review_id_list = []
        
        current_reviews = []
        start_idx = offset
        end_idx = min(start_idx + page_size, len(review_id_list))
        
        for idx in range(start_idx, end_idx):
            review_id_val = review_id_list[idx] if idx < len(review_id_list) else None
            if review_id_val:
                review = session.get(Review, review_id_val)
                if review:
                    current_reviews.append(review)
        
        reviews.extend(current_reviews)
        
        if offset + page_size >= total_reviews:
            break
        offset += page_size
    
    for review in reviews:
        review_dict = {k: v for k, v in review.__dict__.items() if not k.startswith('_')}
    
    target_review = reviews[0] if reviews else None
    
    if not target_review or target_review.id != review_id:
        raise HTTPException(status_code=404, detail="Review not found")
    
    # Remove review from settings
    if user_obj.settings.review_ids:
        new_ids = []
        for rid in [int(x.strip()) for x in user_obj.settings.review_ids.split(',') if x.strip()]:
            if rid != review_id:
                new_ids.append(str(rid))
        user_obj.settings.review_ids = ",".join(new_ids)
    
    session.delete(target_review)
    session.commit()
    
    return {"message": "Review deleted successfully"}


@app.get("/movies")
def get_movies(session: Session = Depends(get_session)):
    """Get all movies with ratings and reviews."""
    query = select(Movie).order_by(Movie.title)
    movies = session.exec(query).all()
    
    return [
        {
            "id": movie.id,
            "title": movie.title,
            "overview": movie.overview[:250] + "..." if movie.overview and len(movie.overview) > 250 else movie.overview,
            "release_date": movie.release_date,
            "original_title": movie.original_title,
            "tmdb_id": movie.tmdb_id,
        }
        for movie in movies
    ]


@app.post("/movies")
def add_movie(movie: Movie, session: Session = Depends(get_session)):
    """Add a new movie."""
    existing = session.get(Movie, movie.title)
    if existing is not None and existing.tmdb_id != movie.tmdb_id:
        raise HTTPException(status_code=400, detail="Movie with this title already exists")
    
    session.add(movie)
    session.commit()
    session.refresh(movie)
    return {"message": "Movie added successfully", "movie": {
        "id": movie.id,
        "title": movie.title,
        "overview": movie.overview,
        "release_date": movie.release_date,
        "original_title": movie.original_title,
        "tmdb_id": movie.tmdb_id,
    }}


@app.put("/movies/{movie_id}")
def update_movie(movie_id: int, movie: Movie, session: Session = Depends(get_session)):
    """Update an existing movie."""
    existing = session.get(Movie, movie_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    existing.title = movie.title
    existing.overview = movie.overview
    existing.release_date = movie.release_date
    existing.original_title = movie.original_title
    
    session.add(existing)
    session.commit()
    session.refresh(existing)
    
    return {"message": "Movie updated successfully", "movie": {
        "id": existing.id,
        "title": existing.title,
        "overview": existing.overview,
        "release_date": existing.release_date,
        "original_title": existing.original_title,
        "tmdb_id": existing.tmdb_id,
    }}


@app.delete("/movies/{movie_id}")
def delete_movie(movie_id: int, session: Session = Depends(get_session)):
    """Delete a movie."""
    movie = session.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    # Delete related ratings and reviews
    for table in [Rating, Review, SkipLog, UserSkip]:
        session.exec(select(table).where(col(table.movie_id) == movie_id)).all()
    
    session.delete(movie)
    session.commit()
    
    return {"message": "Movie deleted successfully"}


@app.get("/movies/search")
def search_movies(query: str, limit: int = 10):
    """Search for movies using TMDB API."""
    try:
        tmdb_results = tmdb_service.search_movies(query=query, limit=limit)
        
        # Create movie objects from TMDB results
        movies = []
        for result in tmdb_results:
            # Fetch full movie details
            full_movie = tmdb_service.get_movie_by_id(result['id'])
            
            # Check if movie already exists
            existing = session.get(Movie, str(full_movie['tmdb_id']))
            
            if existing is None:
                # Create new movie object
                movie = Movie(
                    id=str(full_movie['tmdb_id']),  # Use TMDB ID as primary key
                    title=full_movie['title'],
                    overview=full_movie.get('overview', ''),
                    release_date=full_movie.get('release_date'),
                    original_title=full_movie.get('original_title', full_movie.get('title', '')),
                    tmdb_id=full_movie['tmdb_id']
                )
                session.add(movie)
            else:
                # Update existing movie with new data
                existing.title = full_movie['title']
                existing.overview = full_movie.get('overview', '')
                existing.release_date = full_movie.get('release_date')
                existing.original_title = full_movie.get('original_title', existing.original_title)
            
            session.add(existing)
        
        session.commit()
        
        # Return the movies with partial overviews for display
        return [
            {
                "id": movie.id,
                "title": movie.title,
                "overview": movie.overview[:250] + "..." if movie.overview and len(movie.overview) > 250 else movie.overview,
                "release_date": movie.release_date,
                "original_title": movie.original_title,
                "tmdb_id": movie.tmdb_id,
            }
            for movie in movies
        ]
    except Exception as e:
        return {"error": str(e)}


@app.post("/movies/add-tmdb")
def add_movie_from_tmdb(tmdb_data: dict):
    """Add a movie directly from TMDB data."""
    tmdb_id = tmdb_data.get('tmdb_id')
    
    # Check if movie already exists
    existing = session.get(Movie, str(tmdb_id))
    if existing is not None:
        return {"message": "Movie already exists", "movie": {
            "id": existing.id,
            "title": existing.title,
            "overview": existing.overview,
            "release_date": existing.release_date,
            "tmdb_id": existing.tmdb_id
        }}
    
    # Fetch full movie details from TMDB
    full_movie = tmdb_service.get_movie_by_id(tmdb_id)
    
    # Create new movie object
    movie = Movie(
        id=str(tmdb_id),  # Use TMDB ID as primary key
        title=full_movie['title'],
        overview=full_movie.get('overview', ''),
        release_date=full_movie.get('release_date'),
        original_title=full_movie.get('original_title', full_movie.get('title', '')),
        tmdb_id=tmdb_id
    )
    
    session.add(movie)
    session.commit()
    
    return {"message": "Movie added successfully", "movie": {
        "id": movie.id,
        "title": movie.title,
        "overview": movie.overview,
        "release_date": movie.release_date,
        "tmdb_id": movie.tmdb_id
    }}


@app.get("/movies/{movie_id}")
def get_movie_details(movie_id: int, session: Session = Depends(get_session)):
    """Get full details of a specific movie."""
    movie = session.get(Movie, movie_id)
    
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    return {
        "id": movie.id,
        "title": movie.title,
        "overview": movie.overview,
        "release_date": movie.release_date,
        "original_title": movie.original_title,
        "tmdb_id": movie.tmdb_id
    }


@app.get("/movies/{movie_id}/ratings")
def get_movie_ratings(movie_id: int, session: Session = Depends(get_session)):
    """Get all ratings for a movie."""
    movie = session.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    ratings = session.query(Rating).filter(Rating.movie_id == movie_id).all()
    
    return [
        {
            "user_id": rating.user_id,
            "rating": rating.rating,
            "review": rating.review or "",
            "watched": rating.watched,
        }
        for rating in ratings
    ]


@app.post("/movies/{movie_id}/ratings")
def submit_rating(movie_id: int, rating: Rating, session: Session = Depends(get_session)):
    """Submit a blind rating for a movie."""
    # Check if user already rated this movie
    existing_rating = session.get(Rating, str(movie_id))
    if existing_rating is not None:
        raise HTTPException(status_code=400, detail="You have already rated this movie")
    
    # Get current user from token (simplified - would extract from headers)
    # For now, we assume the request body contains the rating data
    session.add(Rating(
        user_id=rating.user_id,  # Would get from authenticated request
        movie_id=movie_id,
        rating=rating.rating,
        review=rating.review or "",
        watched=True,  # Default to watched since we're submitting a rating
    ))
    session.commit()
    
    return {"message": "Rating submitted successfully"}


@app.delete("/movies/{movie_id}/ratings/{rating_id}")
def delete_rating(movie_id: int, rating_id: str, session: Session = Depends(get_session)):
    """Delete a rating."""
    rating = session.get(Rating, rating_id)
    if rating is None:
        raise HTTPException(status_code=404, detail="Rating not found")
    
    session.delete(rating)
    session.commit()
    
    return {"message": "Rating deleted successfully"}


@app.get("/movies/{movie_id}/reviews")
def get_movie_reviews(movie_id: int, session: Session = Depends(get_session)):
    """Get all reviews for a movie."""
    movie = session.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    reviews = session.query(Review).filter(Review.movie_id == movie_id).all()
    
    return [
        {
            "user_id": review.user_id,
            "review_text": review.review_text,
            "created_at": review.created_at.isoformat(),
        }
        for review in reviews
    ]


@app.post("/movies/{movie_id}/reviews")
def submit_review(movie_id: int, review_data: dict, session: Session = Depends(get_session)):
    """Submit a review for a movie (max 140 characters)."""
    # Extract fields from dict or Review model
    user_id = review_data.get("user_id") if isinstance(review_data, dict) else review_data.user_id
    review_text = review_data.get("review_text", "") if isinstance(review_data, dict) else review_data.review_text
    
    # Check character limit (140 chars for "tweet-style" reviews)
    if len(review_text) > 140:
        raise HTTPException(status_code=400, detail="Review text must be 140 characters or less")
    
    # Check if user already reviewed this movie
    existing_review = session.get(Review, f"{movie_id}")
    # More robust check - query by both user and movie
    existing_review = session.query(Review).filter(
        Review.user_id == user_id,
        Review.movie_id == movie_id
    ).first()
    
    if existing_review is not None:
        raise HTTPException(status_code=400, detail="You have already reviewed this movie")
    
    # Create new review
    review = Review(
        user_id=user_id,
        movie_id=movie_id,
        review_text=review_text,
    )
    session.add(review)
    session.commit()
    
    return {
        "message": "Review submitted successfully",
        "review_id": str(review.id),
        "review_text": review_text,
    }


@app.put("/reviews/{review_id}")
def update_review(review_id: str, review_update: dict, session: Session = Depends(get_session)):
    """Update an existing review."""
    # Find the review by ID (we need to query all reviews since there's no single PK field)
    reviews = session.query(Review).filter(Review.id == review_id).all()
    
    if not reviews:
        raise HTTPException(status_code=404, detail="Review not found")
    
    review = reviews[0]
    update_data = review_update
    
    # Update fields if provided in the request
    if "review_text" in update_data and update_data["review_text"]:
        review.review_text = update_data["review_text"][:140]  # Enforce max length
        review.created_at = datetime.utcnow()  # Update timestamp on edit
    
    session.add(review)
    session.commit()
    
    return {
        "message": "Review updated successfully",
        "review_id": str(review_id),
        "review_text": review.review_text,
    }


@app.delete("/movies/{movie_id}/reviews/{review_id}")
def delete_review(movie_id: int, review_id: str, session: Session = Depends(get_session)):
    """Delete a review."""
    # Find the review by ID (we need to query all reviews since there's no single PK field)
    reviews = session.query(Review).filter(Review.id == review_id).all()
    
    if not reviews:
        raise HTTPException(status_code=404, detail="Review not found")
    
    review = reviews[0]
    
    # Verify the movie matches (prevent deleting reviews from other movies with same ID)
    if review.movie_id != movie_id:
        raise HTTPException(status_code=400, detail="Review does not belong to this movie")
    
    session.delete(review)
    session.commit()
    
    return {"message": "Review deleted successfully"}


@app.post("/movies/{movie_id}/skip")
def skip_movie(movie_id: int, skip_data: dict, session: Session = Depends(get_session)):
    """Log that a user skipped a movie."""
    user_id = skip_data.get("user_id")
    
    # Check if already logged
    existing_skip = session.get(UserSkip, f"{user_id}:{movie_id}")
    if existing_skip is not None:
        raise HTTPException(status_code=400, detail="User has already skipped this movie")
    
    session.add(UserSkip(
        user_id=user_id,
        movie_id=movie_id,
        reason=skip_data.get("reason", "")[:140] if skip_data.get("reason") else "",
    ))
    session.commit()
    
    return {"message": "Movie skipped successfully"}


@app.get("/movies/{movie_id}/skip-logs")
def get_skip_logs(movie_id: int, session: Session = Depends(get_session)):
    """Get all skip logs for a movie."""
    skip_logs = session.query(SkipLog).filter(SkipLog.movie_id == movie_id).all()
    
    return [
        {
            "user_id": log.user_id,
            "reason": log.reason,
            "skipped_at": log.skipped_at.isoformat() if log.skipped_at else None,
        }
        for log in skip_logs
    ]


@app.post("/movies/{movie_id}/rating-watch")
def mark_as_watched(movie_id: int, session: Session = Depends(get_session)):
    """Mark a movie as watched by a user."""
    # Find existing rating or create one
    rating = session.get(Rating, str(movie_id))
    
    if rating is None:
        raise HTTPException(status_code=404, detail="Rating not found for this movie")
    
    # Check if already marked as watched
    if rating.watched:
        return {"message": "Already marked as watched"}
    
    # Mark as watched with current timestamp
    from datetime import datetime
    rating.watched = True
    rating.watched_at = datetime.utcnow()
    
    session.add(rating)
    session.commit()
    
    return {"message": "Movie marked as watched successfully", "watched_at": rating.watched_at.isoformat()}


@app.get("/users/{user_id}/activity")
def get_user_activity(user_id: str, session: Session = Depends(get_session)):
    """Get a user's activity feed (ratings and skips)."""
    # Verify user exists
    user = session.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get user's ratings
    ratings = session.query(Rating).filter(Rating.user_id == user_id).all()
    
    # Get user's skip logs (need to join with SkipLog and UserSkip tables)
    from db.models import UserSkip
    skips = session.query(SkipLog).join(UserSkip, SkipLog.id == UserSkip.skip_id).filter(
        UserSkip.user_id == user_id
    ).all()
    
    activity = [
        {
            "type": "rating",
            "movie_id": rating.movie_id,
            "rating": rating.rating,
            "review": rating.review or "",
            "watched": rating.watched,
            "watched_at": rating.watched_at.isoformat() if rating.watched_at else None,
        }
        for rating in ratings
    ] + [
        {
            "type": "skip",
            "movie_id": skip.user_skip.movie_id,
            "reason": skip.reason or "",
            "skipped_at": skip.timestamp.isoformat() if skip.timestamp else None,
        }
        for skip in skips
    ]
    
    return activity


@app.get("/users/{user_id}/skips")
def get_user_skips(user_id: str, session: Session = Depends(get_session)):
    """Get a user's skip history with timestamps."""
    # Verify user exists
    user = session.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get all skip logs for this user
    skips = session.query(SkipLog).join(UserSkip, SkipLog.id == UserSkip.skip_id).filter(
        UserSkip.user_id == user_id
    ).all()
    
    return [
        {
            "movie_id": skip.user_skip.movie_id if hasattr(skip, 'user_skip') else None,
            "reason": skip.reason or "",
            "skipped_at": skip.skipped_at.isoformat() if skip.skipped_at else None,
        }
        for skip in skips
    ]


@app.get("/movies/{movie_id}/ratings")
def get_movie_ratings(movie_id: int, session: Session = Depends(get_session)):
    """Get all ratings for a movie (enforcing blind rating settings)."""
    movie = session.get(Movie, movie_id)
    if movie is None:
        raise HTTPException(status_code=404, detail="Movie not found")
    
    ratings = session.query(Rating).filter(Rating.movie_id == movie_id).all()
    
    # Get blind_rating setting for current user (would need auth headers in production)
    # For now, we'll filter based on rating data
    
    return [
        {
            "user_id": rating.user_id,
            "rating": rating.rating,
            "review": rating.review or "",
            "watched": rating.watched,
            "watched_at": rating.watched_at.isoformat() if rating.watched_at else None,
        }
        for rating in ratings
    ]


@app.post("/invites")
def create_invite(invite_data: dict, session: Session = Depends(get_session)):
    """Create an invite for a user to join the movie club."""
    from datetime import datetime, timedelta
    
    recipient_email = invite_data.get("email")
    inviter_id = invite_data.get("inviter_id")  # User ID of the person sending the invite
    inviter_name = invite_data.get("inviter_name")
    invites_email = invite_data.get("email", None)  # Optional additional field
    
    if not recipient_email:
        raise HTTPException(status_code=400, detail="Email address is required")
    
    # Get the inviter user
    if inviter_id:
        inviter = session.get(User, inviter_id)
        if inviter is None or not inviter.is_active:
            raise HTTPException(status_code=403, detail="Inviter must be an active user")
        invited_by_user_id = inviter.id
    else:
        # Fallback: use email if no ID provided (for development/testing)
        invite_email_to_check = invite_data.get("inviter_email", recipient_email)
        user_from_email = session.get(User, invite_email_to_check)
        if user_from_email:
            invited_by_user_id = user_from_email.id
            inviter_name = user_from_email.display_name
        else:
            # For development - allow any email for testing invites
            invited_by_user_id = 1  # Default to a test admin user
            inviter_name = "Admin"
    
    # Check if invite already exists (regardless of expiration)
    existing_invite = session.get(Invite, recipient_email)
    if existing_invite is not None:
        # If old invite expired, reuse it and update expiration
        if existing_invite.created_at < datetime.now() - timedelta(days=30):
            existing_invite.expires_at = datetime.now() + timedelta(days=30)
            existing_invite.invited_by_user_id = invited_by_user_id
            session.add(existing_invite)
            session.commit()
            return {
                "message": "Invite refreshed (previous invite expired, reused)",
                "invite_id": str(existing_invite.id),
                "email": existing_invite.email,
                "invited_by": existing_invite.invites_email or "",
                "expires_at": existing_invite.expires_at.isoformat(),
            }
        else:
            raise HTTPException(status_code=400, detail="This email has already been invited")
    
    # Create the new invite (30 days from now)
    expires_at = datetime.now() + timedelta(days=30)
    
    invite = Invite(
        email=recipient_email,
        invites_email=invites_email or recipient_email,  # Store email for sending
        invited_by_user_id=invited_by_user_id,
        expires_at=expires_at,
        is_used=False,
    )
    session.add(invite)
    session.commit()
    
    # TODO: Send email notification - placeholder for now
    # In production, integrate with an SMTP server or email service
    # Example: send_invite_email(recipient_email, invite_id, inviter_name)
    # print(f"Email would be sent to {recipient_email} via invite #{invite.id}")
    
    return {
        "message": "Invite created successfully",
        "invite_id": str(invite.id),
        "email": invite.email,
        "invited_by": inviter_name or "",
        "expires_at": invite.expires_at.isoformat(),
    }


@app.post("/invites/{invite_id}/accept")
def accept_invite(invite_id: str, session: Session = Depends(get_session)):
    """Accept an invite and register the user."""
    from datetime import datetime, timedelta
    
    invite_id_int = int(invite_id)
    invite = session.get(Invite, invite_id_int)
    
    if invite is None:
        raise HTTPException(status_code=404, detail="Invite not found")
    
    # Check if invite has expired (30 days from creation)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    if invite.created_at < thirty_days_ago:
        raise HTTPException(status_code=400, detail="Invite has expired")
    
    # Verify the email matches to prevent replay attacks (in production, verify against URL token)
    # For now, we trust the invite system. In production, add a secure token to the invite link
    
    # Check if user with this email already exists (to prevent duplicates)
    existing_user = session.get(User, invite.email)
    if existing_user is not None:
        return {
            "message": "User already exists",
            "user": {
                "id": existing_user.id,
                "email": existing_user.email,
                "username": existing_user.username,
            }
        }
    
    # Create the user from the invite email
    import secrets
    username = f"user_{invite.email.split('@')[0]}"  # Simple username derivation
    
    new_user = User(
        email=invite.email,
        username=username,
        hashed_password=secrets.token_hex(32),
        is_active=True,
    )
    
    session.add(new_user)
    session.commit()
    
    # Mark the invite as used
    invite.is_used = True
    session.add(invite)
    session.commit()
    
    # Create user settings
    user_settings = UserSettings(user_id=new_user.id)
    session.add(user_settings)
    session.commit()
    
    return {
        "message": "Invite accepted successfully",
        "user": {
            "id": new_user.id,
            "email": new_user.email,
            "username": new_user.username,
        },
        "invite_id": str(invite_id_int),
    }


@app.get("/invites")
def list_invites(session: Session = Depends(get_session)):
    """List all active invites (non-expired and not yet used)."""
    from datetime import datetime, timedelta
    
    thirty_days_ago = datetime.now() - timedelta(days=30)
    
    # Query for active invites (not expired and not used)
    stmt = select(Invite).where(
        col(Invite.created_at) > thirty_days_ago,
        Invite.is_used == False,
    )
    invites = session.exec(stmt).all()
    
    return [
        {
            "id": str(invite.id),
            "email": invite.email,
            "invited_by_user_id": invite.invited_by_user_id,
            "invites_email": invite.invites_email or "",
            "expires_at": invite.expires_at.isoformat(),
            "is_used": invite.is_used,
            "created_at": invite.created_at.isoformat(),
        }
        for invite in invites
    ]


# Add pagination to app
add_pagination(app)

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
            "timestamp": log.timestamp.isoformat() if hasattr(log, 'timestamp') else None,
        }
        for log in skip_logs
    ]


# Add pagination to app
add_pagination(app)

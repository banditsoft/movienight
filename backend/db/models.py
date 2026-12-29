"""Database models for The Fellowship of the Reel using SQLModel."""
from datetime import datetime, timedelta
from typing import List, Optional
from sqlmodel import SQLModel, Field, Relationship, Column

# Password hash field type
class PasswordHash(Column):
    """Custom column type to store hex-encoded passwords."""
    pass


class User(SQLModel, table=True):
    """User account with invite-only access."""
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, nullable=False, max_length=255)
    username: str = Field(unique=True, index=True, nullable=False, max_length=100)
    password: str = Field(nullable=False, max_length=64)  # Hex-encoded password
    display_name: str = Field(nullable=False, max_length=100)
    is_active: bool = Field(default=False)  # Pending admin approval
    is_admin: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, on_update=lambda: datetime.utcnow(), nullable=False)

    # Relationships
    ratings: List["Rating"] = Relationship(back_populates="user", sa_relationship_kwargs={"lazy": "selectin"})
    reviews: List["Review"] = Relationship(back_populates="user", sa_relationship_kwargs={"lazy": "selectin"})
    skips: List["SkipLog"] = Relationship(back_populates="user", sa_relationship_kwargs={"lazy": "selectin"})
    settings: Optional["UserSettings"] = Relationship(back_populates="user", sa_relationship_kwargs={"lazy": "joined"})
    notifications: List["Notification"] = Relationship(back_populates="user", sa_relationship_kwargs={"lazy": "selectin"})
    invites_sent: List["Invite"] = Relationship(back_populates="invited_by", sa_relationship_kwargs={"lazy": "selectin"})


class Movie(SQLModel, table=True):
    """Movie with TMDB metadata."""
    __tablename__ = "movies"

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(nullable=False, max_length=255)
    tmdb_id: int | None = Field(default=None, unique=True, index=True, nullable=True)  # Optional - for existing movies
    original_title: str | None = Field(default=None, max_length=255)
    overview: str | None = Field(default=None)
    poster_path: str | None = Field(default=None, max_length=500)
    backdrop_path: str | None = Field(default=None, max_length=500)
    release_date: str | None = Field(default=None, max_length=10)  # Format: YYYY-MM-DD
    vote_average: float | None = Field(default=None)
    runtime: int | None = Field(default=None)  # In minutes
    genre_ids: str | None = Field(default=None, max_length=255)  # JSON array of TMDB genre IDs
    imdb_id: str | None = Field(default=None, unique=True, max_length=20)
    added_by_user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    is_active: bool = Field(default=True, nullable=False)

    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, on_update=lambda: datetime.utcnow(), nullable=False)

    # Relationships
    added_by: User = Relationship("User", foreign_key_field="added_by_user_id", sa_relationship_kwargs={"lazy": "joined"})
    ratings: List["Rating"] = Relationship(back_populates="movie", sa_relationship_kwargs={"lazy": "selectin"})
    reviews: List["Review"] = Relationship(back_populates="movie", sa_relationship_kwargs={"lazy": "selectin"})
    skips: List["SkipLog"] = Relationship(back_populates="movie", sa_relationship_kwargs={"lazy": "selectin"})


class Rating(SQLModel, table=True):
    """User rating for a movie (blind until user rates their own)."""
    __tablename__ = "ratings"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    movie_id: int = Field(foreign_key="movies.id", index=True, nullable=False)
    rating_value: int = Field(nullable=False, ge=1, le=10)  # 1-10
    watched: bool = Field(default=False, nullable=False)  # Track if user watched the movie
    watched_at: datetime | None = Field(default=None, nullable=True)  # When user marked as watched

    reviewed_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    user: User = Relationship("User", foreign_key_field="user_id", sa_relationship_kwargs={"lazy": "joined"})
    movie: Movie = Relationship("Movie", foreign_key_field="movie_id", sa_relationship_kwargs={"lazy": "joined"})


class Review(SQLModel, table=True):
    """User review for a movie (max 140 characters)."""
    __tablename__ = "reviews"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    movie_id: int = Field(foreign_key="movies.id", index=True, nullable=False)
    review_text: str = Field(nullable=False, max_length=140)  # Max ~140 chars
    
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    user: User = Relationship("User", foreign_key_field="user_id", sa_relationship_kwargs={"lazy": "joined"})
    movie: Movie = Relationship("Movie", foreign_key_field="movie_id", sa_relationship_kwargs={"lazy": "joined"})


class SkipLog(SQLModel, table=True):
    """Log when a user skips a movie."""
    __tablename__ = "skip_logs"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    movie_id: int = Field(foreign_key="movies.id", index=True, nullable=False)
    
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    skipped_at: datetime | None = Field(default=None, nullable=True)  # When user marked as skipped
    skipped_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)  # When user marked as skip

    # Relationships
    user: User = Relationship("User", foreign_key_field="user_id", sa_relationship_kwargs={"lazy": "joined"})
    movie: Movie = Relationship("Movie", foreign_key_field="movie_id", sa_relationship_kwargs={"lazy": "joined"})


# User settings model for preferences
class UserSettings(SQLModel, table=True):
    """User application settings and preferences."""
    __tablename__ = "user_settings"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True, index=True, nullable=False)
    notification_new_movies: bool = Field(default=True)
    notification_new_ratings: bool = Field(default=False)
    notification_new_reviews: bool = Field(default=False)
    dark_mode: bool = Field(default=True)
    sort_by_popularity: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    updated_at: datetime = Field(default_factory=datetime.utcnow, on_update=lambda: datetime.utcnow(), nullable=False)

    # Relationships
    user: User = Relationship("User", foreign_key_field="user_id", sa_relationship_kwargs={"lazy": "joined"})


# Notification model for in-app notifications
class Notification(SQLModel, table=True):
    """User notification system."""
    __tablename__ = "notifications"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    title: str = Field(nullable=False, max_length=255)
    message: str = Field(nullable=False)
    read: bool = Field(default=False)
    notification_type: str = Field(default="info")  # info, success, warning, error
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    user: User = Relationship("User", foreign_key_field="user_id", sa_relationship_kwargs={"lazy": "joined"})


# Invite model for member invitations
class Invite(SQLModel, table=True):
    """Email invitation to join the movie club."""
    __tablename__ = "invites"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, nullable=False, max_length=255)
    invited_by_user_id: int = Field(foreign_key="users.id", index=True, nullable=False)
    invites_email: str | None = Field(default=None, max_length=255)  # Email address to send invite to
    expires_at: datetime = Field(nullable=False)
    is_used: bool = Field(default=False, nullable=False)
    created_at: datetime = Field(default_factory=datetime.utcnow, nullable=False)

    # Relationships
    invited_by: User = Relationship("User", foreign_key_field="invited_by_user_id", sa_relationship_kwargs={"lazy": "joined"})

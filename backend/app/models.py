"""SQLModel database models for Movie Night."""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import CheckConstraint, Column, Text, UniqueConstraint
from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=255)
    display_name: str = Field(max_length=100)
    password_hash: str = Field(max_length=255)
    avatar_color: str = Field(default="#3b82f6", max_length=16)
    is_active: bool = Field(default=True)
    is_admin: bool = Field(default=False)
    email_verified_at: Optional[datetime] = Field(default=None)
    last_seen_at: Optional[datetime] = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class UserSettings(SQLModel, table=True):
    __tablename__ = "user_settings"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True, index=True)
    notification_new_movies: bool = Field(default=True)
    notification_new_ratings: bool = Field(default=False)
    notification_new_reviews: bool = Field(default=False)
    updated_at: datetime = Field(default_factory=utcnow)


class Group(SQLModel, table=True):
    """An isolated movie club (tenant) with its own movie list, members, and picker."""
    __tablename__ = "groups"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, max_length=100)
    movie_list_heading: str = Field(default="Shared Movie List", max_length=100)
    logo_url: str = Field(default="", sa_column=Column(Text, nullable=False, default=""))
    logo_bg: str = Field(default="none", max_length=16)
    picker_max_nominations: int = Field(default=1, ge=1, le=5)
    created_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class GroupMember(SQLModel, table=True):
    """Membership linking a user account to a movie group with optional per-group admin role."""
    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_group_member"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="groups.id", index=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    is_admin: bool = Field(default=False)
    joined_at: datetime = Field(default_factory=utcnow)


class Invite(SQLModel, table=True):
    __tablename__ = "invites"

    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="groups.id", index=True)
    token: str = Field(unique=True, index=True, max_length=128)
    display_name: str = Field(default="", max_length=100)
    email: Optional[str] = Field(default=None, index=True, max_length=255)
    invited_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    expires_at: datetime
    used_at: Optional[datetime] = Field(default=None)
    used_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    email_sent_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow)


class Movie(SQLModel, table=True):
    __tablename__ = "movies"
    __table_args__ = (
        UniqueConstraint("group_id", "tmdb_id", name="uq_movie_group_tmdb"),
        UniqueConstraint("group_id", "imdb_id", name="uq_movie_group_imdb"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="groups.id", index=True)
    title: str = Field(index=True, max_length=255)
    original_title: Optional[str] = Field(default=None, max_length=255)
    release_year: Optional[int] = Field(default=None, index=True)
    release_date: Optional[str] = Field(default=None, max_length=10)
    overview: Optional[str] = Field(default=None)
    poster_url: Optional[str] = Field(default=None, max_length=500)
    backdrop_url: Optional[str] = Field(default=None, max_length=500)
    genres: Optional[str] = Field(default=None, max_length=500)  # JSON array of genre names
    runtime: Optional[int] = Field(default=None)
    tmdb_id: Optional[int] = Field(default=None, index=True)
    imdb_id: Optional[str] = Field(default=None, max_length=20)
    tmdb_rating: Optional[float] = Field(default=None)
    added_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)
    updated_at: datetime = Field(default_factory=utcnow)


class WatchStatus(SQLModel, table=True):
    """Independent per-user watched status (decoupled from ratings)."""
    __tablename__ = "watch_statuses"
    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_watch_user_movie"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    movie_id: int = Field(foreign_key="movies.id", index=True)
    watched_at: datetime = Field(default_factory=utcnow)


class Rating(SQLModel, table=True):
    """User rating (1-10 IMDb-style) with server-side blind-rating reveal."""
    __tablename__ = "ratings"
    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_rating_user_movie"),
        CheckConstraint("rating_value >= 1 AND rating_value <= 10", name="ck_rating_range"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    movie_id: int = Field(foreign_key="movies.id", index=True)
    rating_value: int = Field(ge=1, le=10)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Review(SQLModel, table=True):
    """Short user review (max 140 characters, one per user per movie)."""
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_review_user_movie"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    movie_id: int = Field(foreign_key="movies.id", index=True)
    review_text: str = Field(max_length=140)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class SkipLog(SQLModel, table=True):
    """Tracks when a member skips a movie, with an optional short reason."""
    __tablename__ = "skip_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "movie_id", name="uq_skip_user_movie"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    movie_id: int = Field(foreign_key="movies.id", index=True)
    reason: Optional[str] = Field(default=None, max_length=140)
    skipped_at: datetime = Field(default_factory=utcnow)


class PasswordResetToken(SQLModel, table=True):
    """One-time password reset link token generated by an admin."""
    __tablename__ = "password_reset_tokens"

    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(unique=True, index=True, max_length=128)
    user_id: int = Field(foreign_key="users.id", index=True)
    expires_at: datetime
    used_at: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default=utcnow)


class Notification(SQLModel, table=True):
    """In-app notification delivered to a user based on their preferences."""
    __tablename__ = "notifications"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    group_id: Optional[int] = Field(default=None, foreign_key="groups.id", index=True)
    actor_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    movie_id: Optional[int] = Field(default=None, foreign_key="movies.id", index=True)
    type: str = Field(max_length=32, index=True)  # new_movie | new_rating | new_review
    title: str = Field(max_length=140)
    body: str = Field(max_length=280)
    link: str = Field(max_length=255)
    is_read: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)


class PushSubscription(SQLModel, table=True):
    """Web Push (VAPID) subscription for a user's browser/PWA device."""
    __tablename__ = "push_subscriptions"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    endpoint: str = Field(unique=True, max_length=1024)
    p256dh: str = Field(max_length=255)
    auth: str = Field(max_length=255)
    user_agent: Optional[str] = Field(default=None, max_length=255)
    created_at: datetime = Field(default_factory=utcnow)


class AppSecret(SQLModel, table=True):
    """Auto-generated server secrets persisted in Postgres when env vars are unset."""
    __tablename__ = "app_secrets"

    key: str = Field(primary_key=True, max_length=64)
    value: str = Field(max_length=2048)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class AppSetting(SQLModel, table=True):
    """Non-secret runtime club settings configurable by admins."""
    __tablename__ = "app_settings"

    key: str = Field(primary_key=True, max_length=64)
    value: str = Field(max_length=255)
    updated_at: datetime = Field(default_factory=utcnow)


class PickerRound(SQLModel, table=True):
    """A group movie night picker poll/spin round (completed rounds serve as history)."""
    __tablename__ = "picker_rounds"

    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="groups.id", index=True)
    status: str = Field(default="open", index=True, max_length=20)  # open | spinning | completed
    created_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id", index=True)
    max_nominations: int = Field(default=1, ge=1, le=5)
    participants_json: str = Field(default="[]")  # JSON list of {"user_id": int, "ready": bool}
    winner_movie_id: Optional[int] = Field(default=None, foreign_key="movies.id", index=True)
    winner_nominated_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    winner_index: Optional[int] = Field(default=None)
    spin_started_at: Optional[datetime] = Field(default=None)
    spin_duration_ms: int = Field(default=4500)
    completed_at: Optional[datetime] = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)
    updated_at: datetime = Field(default_factory=utcnow)


class PickerNomination(SQLModel, table=True):
    """A movie nominated by a participant during a group picker round."""
    __tablename__ = "picker_nominations"
    __table_args__ = (
        UniqueConstraint("round_id", "user_id", "movie_id", name="uq_picker_nom_round_user_movie"),
    )

    id: Optional[int] = Field(default=None, primary_key=True)
    round_id: int = Field(foreign_key="picker_rounds.id", index=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    movie_id: int = Field(foreign_key="movies.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)

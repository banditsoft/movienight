"""Pydantic request and response schemas."""
from datetime import datetime
import re
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL_RE.match(cleaned) or len(cleaned) > 255:
        raise ValueError("Please enter a valid email address")
    return cleaned


# --- Shared helpers ---

class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str
    avatar_color: str
    is_admin: bool = False
    is_online: bool = False


# --- Auth ---

class LoginRequest(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1)
    invite_token: Optional[str] = Field(default=None, max_length=128)


class RegisterRequest(BaseModel):
    token: str = Field(min_length=1)
    display_name: str = Field(min_length=1, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        return _validate_email(cleaned)


class SetupRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    display_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=128)
    group_name: Optional[str] = Field(default=None, max_length=100)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return _validate_email(v)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"
    joined_group_id: Optional[int] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    display_name: str
    avatar_color: str
    is_active: bool
    is_admin: bool
    is_online: bool = False
    last_seen_at: Optional[datetime] = None
    created_at: datetime


# --- Groups ---

class GroupSummary(BaseModel):
    id: int
    name: str
    movie_list_heading: str
    logo_url: str
    logo_bg: str = "none"
    picker_max_nominations: int
    is_admin: bool = False  # True if current user is Group Admin or Server Admin
    is_member: bool = True
    member_count: int = 0
    movie_count: int = 0
    created_at: datetime


class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    movie_list_heading: Optional[str] = Field(default=None, max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=255)
    logo_bg: Literal["none", "light", "dark"] = "none"
    picker_max_nominations: int = Field(default=1, ge=1, le=5)
    include_self: bool = True
    member_ids: List[int] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Group name cannot be empty")
        return cleaned


class GroupUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    movie_list_heading: Optional[str] = Field(default=None, max_length=100)
    logo_url: Optional[str] = Field(default=None, max_length=255)
    logo_bg: Optional[Literal["none", "light", "dark"]] = None
    picker_max_nominations: Optional[int] = Field(default=None, ge=1, le=5)

    @field_validator("name")
    @classmethod
    def check_name(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Group name cannot be empty")
        return cleaned


class GroupMemberAddRequest(BaseModel):
    user_id: int
    is_admin: bool = False


class GroupMemberRoleUpdateRequest(BaseModel):
    is_admin: bool


class UserGroupBadge(BaseModel):
    id: int
    name: str
    is_admin: bool = False


class ServerUserOut(BaseModel):
    id: int
    email: str
    display_name: str
    avatar_color: str
    is_active: bool
    is_admin: bool
    is_online: bool
    last_seen_at: Optional[datetime] = None
    created_at: datetime
    groups: List[UserGroupBadge] = Field(default_factory=list)


# --- Invites ---

class InviteCreate(BaseModel):
    display_name: str = Field(min_length=1, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)

    @field_validator("display_name")
    @classmethod
    def check_display_name(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Display name cannot be empty")
        return cleaned

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            return None
        return _validate_email(cleaned)


class InviteOut(BaseModel):
    id: int
    group_id: int
    group_name: str
    token: str
    display_name: str
    email: Optional[str] = None
    invite_url: str
    invited_by: UserBrief
    expires_at: datetime
    used_at: Optional[datetime] = None
    is_expired: bool = False
    is_used: bool = False
    email_sent: bool = False
    email_sent_at: Optional[datetime] = None
    created_at: datetime


class InviteValidationOut(BaseModel):
    valid: bool
    group_id: Optional[int] = None
    group_name: Optional[str] = None
    display_name: Optional[str] = None
    email: Optional[str] = None
    expires_at: Optional[datetime] = None
    account_exists: bool = False
    message: Optional[str] = None


class InviteAcceptRequest(BaseModel):
    token: str = Field(min_length=1)


class InviteAcceptResponse(BaseModel):
    group: GroupSummary
    already_member: bool = False


# --- Movies ---

class MovieCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    original_title: Optional[str] = Field(default=None, max_length=255)
    release_year: Optional[int] = Field(default=None, ge=1888, le=2100)
    release_date: Optional[str] = Field(default=None, max_length=10)
    overview: Optional[str] = None
    poster_url: Optional[str] = Field(default=None, max_length=500)
    backdrop_url: Optional[str] = Field(default=None, max_length=500)
    genres: List[str] = Field(default_factory=list)
    runtime: Optional[int] = Field(default=None, ge=1, le=2000)
    tmdb_id: Optional[int] = None
    imdb_id: Optional[str] = Field(default=None, max_length=20)
    tmdb_rating: Optional[float] = Field(default=None, ge=0, le=10)


class MovieUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    release_year: Optional[int] = Field(default=None, ge=1888, le=2100)
    overview: Optional[str] = None
    poster_url: Optional[str] = Field(default=None, max_length=500)
    genres: Optional[List[str]] = None
    runtime: Optional[int] = Field(default=None, ge=1, le=2000)


class MovieSummary(BaseModel):
    id: int
    title: str
    release_year: Optional[int] = None
    release_date: Optional[str] = None
    poster_url: Optional[str] = None
    genres: List[str] = Field(default_factory=list)
    runtime: Optional[int] = None
    tmdb_id: Optional[int] = None
    imdb_id: Optional[str] = None
    tmdb_rating: Optional[float] = None
    added_by: UserBrief
    watched_by: List[UserBrief] = Field(default_factory=list)
    my_watched: bool = False
    my_rating: Optional[int] = None
    my_skipped: bool = False
    rating_count: int = 0
    review_count: int = 0
    skip_count: int = 0
    average_rating: Optional[float] = None  # Only revealed if current user rated it
    created_at: datetime


class MovieDetail(MovieSummary):
    original_title: Optional[str] = None
    overview: Optional[str] = None
    backdrop_url: Optional[str] = None
    my_review: Optional[str] = None
    my_skip_reason: Optional[str] = None
    ratings_revealed: bool = False


class MovieCounts(BaseModel):
    all: int
    watched: int
    unwatched: int


class MovieListResponse(BaseModel):
    items: List[MovieSummary]
    total: int
    page: int
    page_size: int
    total_pages: int
    counts: MovieCounts


class WatchToggleRequest(BaseModel):
    watched: Optional[bool] = None  # If None, toggles current state


class WatchToggleResponse(BaseModel):
    movie_id: int
    watched: bool
    watched_at: Optional[datetime] = None
    watched_by: List[UserBrief] = Field(default_factory=list)


# --- TMDB ---

class TMDBSearchResult(BaseModel):
    tmdb_id: int
    title: str
    original_title: Optional[str] = None
    release_year: Optional[int] = None
    release_date: Optional[str] = None
    overview: Optional[str] = None
    poster_url: Optional[str] = None
    tmdb_rating: Optional[float] = None
    already_added: bool = False
    existing_movie_id: Optional[int] = None


class TMDBSearchResponse(BaseModel):
    configured: bool
    results: List[TMDBSearchResult] = Field(default_factory=list)
    message: Optional[str] = None


class TMDBImportRequest(BaseModel):
    tmdb_id: int


# --- Ratings (1-10 blind-rating logic) ---

class RatingUpsertRequest(BaseModel):
    rating_value: int = Field(ge=1, le=10)
    mark_watched: bool = True


class RatingEntryOut(BaseModel):
    user: UserBrief
    rating_value: Optional[int] = None  # None when blind-locked for viewer
    is_me: bool = False
    blind_locked: bool = False
    updated_at: datetime


class MovieRatingsResponse(BaseModel):
    movie_id: int
    viewer_has_rated: bool
    viewer_rating: Optional[int] = None
    ratings_revealed: bool
    rating_count: int
    average_rating: Optional[float] = None  # None until viewer rates
    ratings: List[RatingEntryOut] = Field(default_factory=list)


# --- Reviews (140-char limit) ---

class ReviewCreateRequest(BaseModel):
    review_text: str = Field(min_length=1, max_length=140)

    @field_validator("review_text")
    @classmethod
    def strip_text(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Review text cannot be empty")
        if len(cleaned) > 140:
            raise ValueError("Review must be 140 characters or less")
        return cleaned


class ReviewOut(BaseModel):
    id: int
    movie_id: int
    user: UserBrief
    review_text: str
    is_me: bool = False
    created_at: datetime
    updated_at: datetime


# --- Skips ---

class SkipUpsertRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=140)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned if cleaned else None


class SkipOut(BaseModel):
    id: int
    movie_id: int
    user: UserBrief
    reason: Optional[str] = None
    is_me: bool = False
    skipped_at: datetime


# --- Members, Activity & Profile ---

class MemberOut(BaseModel):
    id: int
    display_name: str
    email: Optional[str] = None  # Visible to self and server admins
    avatar_color: str
    is_admin: bool
    is_group_admin: bool = False
    is_active: bool
    is_online: bool
    last_seen_at: Optional[datetime] = None
    created_at: datetime
    movies_added: int = 0
    movies_watched: int = 0
    ratings_count: int = 0
    reviews_count: int = 0
    skips_count: int = 0


class ActivityMovieRef(BaseModel):
    id: int
    title: str
    release_year: Optional[int] = None
    poster_url: Optional[str] = None


class ActivityWatchedItem(BaseModel):
    movie: ActivityMovieRef
    watched_at: datetime


class ActivityRatingItem(BaseModel):
    movie: ActivityMovieRef
    rating_value: Optional[int] = None  # Blind-locked if viewer hasn't rated
    blind_locked: bool = False
    updated_at: datetime


class ActivityReviewItem(BaseModel):
    id: int
    movie: ActivityMovieRef
    review_text: str
    updated_at: datetime


class ActivitySkipItem(BaseModel):
    id: int
    movie: ActivityMovieRef
    reason: Optional[str] = None
    skipped_at: datetime


class MemberProfileResponse(BaseModel):
    member: MemberOut
    watched: List[ActivityWatchedItem] = Field(default_factory=list)
    ratings: List[ActivityRatingItem] = Field(default_factory=list)
    reviews: List[ActivityReviewItem] = Field(default_factory=list)
    skips: List[ActivitySkipItem] = Field(default_factory=list)


class ProfileUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)
    current_password: Optional[str] = Field(default=None, min_length=1)
    avatar_color: Optional[str] = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Email address cannot be empty")
        return _validate_email(cleaned)


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class MemberStatusUpdateRequest(BaseModel):
    is_active: bool


class MemberRoleUpdateRequest(BaseModel):
    is_admin: bool


class MemberAdminUpdateRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[str] = None

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        return _validate_email(v)


class PasswordResetLinkOut(BaseModel):
    token: str
    reset_url: str
    expires_at: datetime
    email_sent: bool = False


class EmailStatusOut(BaseModel):
    configured: bool
    host: Optional[str] = None
    port: Optional[int] = None
    from_email: Optional[str] = None
    use_tls: bool = True
    use_ssl: bool = False


class AdminSettingsOut(BaseModel):
    sidebar_heading: str
    movie_list_heading: str
    sidebar_logo_url: str
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password_set: bool
    smtp_from_email: str
    smtp_from_name: str
    smtp_use_tls: bool
    smtp_use_ssl: bool
    smtp_configured: bool
    tmdb_api_key_set: bool
    tmdb_configured: bool
    vapid_subject: str
    session_expire_days: int = 30


class AdminSettingsUpdateRequest(BaseModel):
    sidebar_heading: Optional[str] = Field(default=None, max_length=100)
    movie_list_heading: Optional[str] = Field(default=None, max_length=100)
    sidebar_logo_url: Optional[str] = Field(default=None, max_length=255)
    smtp_host: Optional[str] = Field(default=None, max_length=255)
    smtp_port: Optional[int] = Field(default=None, ge=1, le=65535)
    smtp_username: Optional[str] = Field(default=None, max_length=255)
    smtp_password: Optional[str] = Field(default=None, max_length=512)
    clear_smtp_password: Optional[bool] = False
    smtp_from_email: Optional[str] = Field(default=None, max_length=255)
    smtp_from_name: Optional[str] = Field(default=None, max_length=100)
    smtp_use_tls: Optional[bool] = None
    smtp_use_ssl: Optional[bool] = None
    tmdb_api_key: Optional[str] = Field(default=None, max_length=255)
    clear_tmdb_api_key: Optional[bool] = False
    vapid_subject: Optional[str] = Field(default=None, max_length=255)
    session_expire_days: Optional[int] = None


class PasswordResetValidationOut(BaseModel):
    valid: bool
    display_name: Optional[str] = None
    email: Optional[str] = None
    expires_at: Optional[datetime] = None
    message: Optional[str] = None


class PasswordResetConfirmRequest(BaseModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return _validate_email(v)


class UserSettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    notification_new_movies: bool = True
    notification_new_ratings: bool = False
    notification_new_reviews: bool = False


class UserSettingsUpdateRequest(BaseModel):
    notification_new_movies: Optional[bool] = None
    notification_new_ratings: Optional[bool] = None
    notification_new_reviews: Optional[bool] = None


# --- Notifications & Web Push ---

class NotificationOut(BaseModel):
    id: int
    group_id: Optional[int] = None
    group_name: Optional[str] = None
    type: str
    title: str
    body: str
    link: str
    movie_id: Optional[int] = None
    actor: Optional[UserBrief] = None
    is_read: bool = False
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: List[NotificationOut]
    unread_count: int


class PushPublicKeyResponse(BaseModel):
    configured: bool
    public_key: Optional[str] = None


class PushSubscriptionKeys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=255)
    auth: str = Field(min_length=1, max_length=255)


class PushSubscriptionCreateRequest(BaseModel):
    endpoint: str = Field(min_length=1, max_length=1024)
    keys: PushSubscriptionKeys


class PushUnsubscribeRequest(BaseModel):
    endpoint: str = Field(min_length=1, max_length=1024)


class PushStatusResponse(BaseModel):
    configured: bool
    subscription_count: int


# ---------------------------------------------------------------------------
# Movie Night Picker Schemas
# ---------------------------------------------------------------------------

class PickerSettingsResponse(BaseModel):
    max_nominations: int = Field(ge=1, le=5)


class PickerSettingsUpdate(BaseModel):
    max_nominations: int = Field(ge=1, le=5)


class PickerParticipantOut(BaseModel):
    user: UserBrief
    ready: bool = False
    nomination_count: int = 0


class PickerNominationOut(BaseModel):
    id: int
    movie: ActivityMovieRef
    user: UserBrief
    created_at: datetime


class PickerRoundOut(BaseModel):
    id: int
    status: str  # open | spinning | completed
    created_by: UserBrief
    max_nominations: int
    participants: List[PickerParticipantOut] = Field(default_factory=list)
    nominations: List[PickerNominationOut] = Field(default_factory=list)
    winner_movie: Optional[ActivityMovieRef] = None
    winner_nominated_by: Optional[UserBrief] = None
    winner_index: Optional[int] = None
    spin_started_at: Optional[datetime] = None
    spin_duration_ms: int = 4500
    completed_at: Optional[datetime] = None
    created_at: datetime


class PickerHistoryEntry(BaseModel):
    id: int
    movie: ActivityMovieRef
    nominated_by: Optional[UserBrief] = None
    participant_count: int = 0
    nomination_count: int = 0
    picked_at: datetime


class PickerStateResponse(BaseModel):
    active_round: Optional[PickerRoundOut] = None
    last_completed_round: Optional[PickerRoundOut] = None
    history: List[PickerHistoryEntry] = Field(default_factory=list)
    max_nominations: int = 1
    online_count: int = 0
    can_start_poll: bool = False
    server_time: datetime


class PickerNominateRequest(BaseModel):
    movie_id: int


class PickerReadyRequest(BaseModel):
    ready: bool


TokenResponse.model_rebuild()

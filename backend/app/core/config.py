"""Application configuration loaded from environment variables."""
from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Movie Night API"
    debug: bool = False

    # Database
    database_url: str = "postgresql://movienight:movienight_dev_secret@db:5432/movienight"

    # Auth / JWT (optional override; auto-generated and stored in DB when blank)
    secret_key: str = ""
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # External APIs
    tmdb_api_key: str = ""

    # Web Push (VAPID) — optional; enables mobile/PWA push notifications
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = ""

    # Optional SMTP relay — enables invite, password reset, and admin test emails.
    # Leave SMTP_HOST blank to disable email (the app works fully without it).
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = ""
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    smtp_timeout_seconds: int = 10

    # CORS & links (CORS_ORIGINS defaults to APP_BASE_URL when blank)
    cors_origins: str = ""
    app_base_url: str = "http://localhost:3001"

    # UI Branding / Headings (runtime configurable)
    sidebar_heading: str = "Movie Night"
    movie_list_heading: str = "Shared Movie List"
    sidebar_logo_url: str = ""

    # Presence threshold (minutes)
    online_window_minutes: int = 5

    # Invites & password resets
    invite_expire_days: int = 30
    password_reset_expire_hours: int = 24

    @property
    def cors_origin_list(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]
        if origins:
            return origins
        base = self.app_base_url.strip().rstrip("/")
        return [base] if base else []

    @property
    def tmdb_configured(self) -> bool:
        key = (self.tmdb_api_key or "").strip()
        return bool(key) and key.lower() not in {"your_api_key_here", "your_tmdb_api_key_here"}

    @property
    def web_push_configured(self) -> bool:
        return bool((self.vapid_public_key or "").strip() and (self.vapid_private_key or "").strip())

    @property
    def smtp_configured(self) -> bool:
        return bool((self.smtp_host or "").strip() and (self.smtp_from_email or "").strip())

    @property
    def effective_smtp_from_name(self) -> str:
        return (self.smtp_from_name or "").strip() or (self.sidebar_heading or "").strip() or "Movie Night"

    @property
    def effective_vapid_subject(self) -> str:
        subj = (self.vapid_subject or "").strip()
        if subj:
            return subj
        return self.app_base_url.strip().rstrip("/") or "mailto:admin@localhost"


@lru_cache
def get_settings() -> Settings:
    return Settings()

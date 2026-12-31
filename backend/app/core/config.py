"""Application bootstrap configuration loaded from environment variables.

Runtime-editable club settings (branding, SMTP relay, TMDB API key, and
VAPID contact email) live in PostgreSQL via `app.services.runtime_settings`.
"""
from functools import lru_cache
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
    access_token_expire_minutes: int = 60 * 24 * 30  # 30 days default (overridden by Admin Settings)

    # Web Push (VAPID) key pair — optional override; auto-generated and stored in DB when blank
    vapid_public_key: str = ""
    vapid_private_key: str = ""

    # Public base URL used in invite & password reset links
    app_base_url: str = "http://localhost:3001"

    # Presence threshold (minutes)
    online_window_minutes: int = 5

    # Invites & password resets
    invite_expire_days: int = 30
    password_reset_expire_hours: int = 24

    # Internal SMTP socket timeout (seconds)
    smtp_timeout_seconds: int = 10

    @property
    def web_push_configured(self) -> bool:
        return bool((self.vapid_public_key or "").strip() and (self.vapid_private_key or "").strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()

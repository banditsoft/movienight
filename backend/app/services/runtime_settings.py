"""DB-backed runtime settings (single source of truth in PostgreSQL).

Non-secret settings live in `app_settings`; external credentials (`smtp_password`,
`tmdb_api_key`) live in `app_secrets` and are excluded from JSON backup exports.
"""
from dataclasses import dataclass
import logging
from threading import Lock
import time
from typing import Any, Dict, Optional

from sqlmodel import Session, select

from app.core.config import get_settings
from app.models import AppSecret, AppSetting, utcnow

logger = logging.getLogger(__name__)

# Keys persisted in `app_settings`
KEY_SIDEBAR_HEADING = "branding.sidebar_heading"
KEY_MOVIE_LIST_HEADING = "branding.movie_list_heading"
KEY_SIDEBAR_LOGO_URL = "branding.sidebar_logo_url"

KEY_SMTP_HOST = "smtp.host"
KEY_SMTP_PORT = "smtp.port"
KEY_SMTP_USERNAME = "smtp.username"
KEY_SMTP_FROM_EMAIL = "smtp.from_email"
KEY_SMTP_FROM_NAME = "smtp.from_name"
KEY_SMTP_USE_TLS = "smtp.use_tls"
KEY_SMTP_USE_SSL = "smtp.use_ssl"

KEY_VAPID_SUBJECT = "vapid.subject"

KEY_SESSION_EXPIRE_DAYS = "security.session_expire_days"
KEY_TOKENS_VALID_AFTER = "security.tokens_valid_after"

ALLOWED_SESSION_EXPIRE_DAYS = {1, 7, 14, 30, 90}
DEFAULT_SESSION_EXPIRE_DAYS = 30

ALL_SETTING_KEYS = {
    KEY_SIDEBAR_HEADING,
    KEY_MOVIE_LIST_HEADING,
    KEY_SIDEBAR_LOGO_URL,
    KEY_SMTP_HOST,
    KEY_SMTP_PORT,
    KEY_SMTP_USERNAME,
    KEY_SMTP_FROM_EMAIL,
    KEY_SMTP_FROM_NAME,
    KEY_SMTP_USE_TLS,
    KEY_SMTP_USE_SSL,
    KEY_VAPID_SUBJECT,
    KEY_SESSION_EXPIRE_DAYS,
    KEY_TOKENS_VALID_AFTER,
}

# Keys persisted in `app_secrets` (excluded from downloadable JSON backups)
SECRET_SMTP_PASSWORD = "smtp_password"
SECRET_TMDB_API_KEY = "tmdb_api_key"
EXCLUDED_BACKUP_SECRET_KEYS = {SECRET_SMTP_PASSWORD, SECRET_TMDB_API_KEY}

DEFAULT_SIDEBAR_HEADING = "Movie Night"
DEFAULT_MOVIE_LIST_HEADING = "Shared Movie List"
DEFAULT_SMTP_PORT = 587

_TMDB_PLACEHOLDERS = {"your_api_key_here", "your_tmdb_api_key_here"}

_lock = Lock()
_loaded = False
_cached_settings: Dict[str, str] = {}
_cached_secrets: Dict[str, str] = {}


@dataclass(frozen=True)
class SmtpRuntimeConfig:
    host: str
    port: int
    username: str
    password: str
    from_email: str
    from_name: str
    use_tls: bool
    use_ssl: bool
    timeout_seconds: int

    @property
    def configured(self) -> bool:
        return bool(self.host.strip() and self.from_email.strip())

    @property
    def effective_from_name(self) -> str:
        return self.from_name.strip() or get_effective_branding()["sidebar_heading"] or DEFAULT_SIDEBAR_HEADING


def _parse_bool(raw: str, default: bool) -> bool:
    val = raw.strip().lower()
    if val in {"1", "true", "yes", "on"}:
        return True
    if val in {"0", "false", "no", "off"}:
        return False
    return default


def _parse_port(raw: str, default: int) -> int:
    try:
        port = int(raw.strip())
        if 1 <= port <= 65535:
            return port
    except (ValueError, TypeError):
        pass
    return default


def load_runtime_settings(session: Session) -> None:
    """Load DB-stored runtime settings and secrets into the in-memory cache."""
    global _loaded
    setting_rows = session.exec(
        select(AppSetting).where(AppSetting.key.in_(ALL_SETTING_KEYS))  # type: ignore[attr-defined]
    ).all()
    secret_rows = session.exec(
        select(AppSecret).where(AppSecret.key.in_(EXCLUDED_BACKUP_SECRET_KEYS))  # type: ignore[attr-defined]
    ).all()

    with _lock:
        _cached_settings.clear()
        for row in setting_rows:
            _cached_settings[row.key] = row.value
        _cached_secrets.clear()
        for row in secret_rows:
            _cached_secrets[row.key] = row.value
        _loaded = True


def _ensure_loaded(session: Optional[Session]) -> None:
    if session is not None and not _loaded:
        load_runtime_settings(session)


def reset_runtime_settings_cache() -> None:
    """Clear the in-memory cache (used by tests and backup restore)."""
    global _loaded
    with _lock:
        _cached_settings.clear()
        _cached_secrets.clear()
        _loaded = False


def _get_setting_value(key: str, default: str, session: Optional[Session] = None) -> str:
    _ensure_loaded(session)
    with _lock:
        if key in _cached_settings:
            return _cached_settings[key]
    return default


def _get_secret_value(key: str, default: str = "", session: Optional[Session] = None) -> str:
    _ensure_loaded(session)
    with _lock:
        if key in _cached_secrets:
            return _cached_secrets[key]
    return default


def _upsert_setting(session: Session, key: str, value: str, now) -> None:
    row = session.get(AppSetting, key)
    if row:
        row.value = value
        row.updated_at = now
        session.add(row)
    else:
        session.add(AppSetting(key=key, value=value, updated_at=now))


def _upsert_secret(session: Session, key: str, value: str, now) -> None:
    row = session.get(AppSecret, key)
    if row:
        row.value = value
        row.updated_at = now
        session.add(row)
    else:
        session.add(AppSecret(key=key, value=value, created_at=now, updated_at=now))


def get_effective_branding(session: Optional[Session] = None) -> Dict[str, str]:
    sidebar_heading = _get_setting_value(KEY_SIDEBAR_HEADING, DEFAULT_SIDEBAR_HEADING, session).strip()
    movie_list_heading = _get_setting_value(KEY_MOVIE_LIST_HEADING, DEFAULT_MOVIE_LIST_HEADING, session).strip()
    sidebar_logo_url = _get_setting_value(KEY_SIDEBAR_LOGO_URL, "", session).strip()
    return {
        "sidebar_heading": sidebar_heading or DEFAULT_SIDEBAR_HEADING,
        "movie_list_heading": movie_list_heading or DEFAULT_MOVIE_LIST_HEADING,
        "sidebar_logo_url": sidebar_logo_url,
    }


def get_effective_smtp(session: Optional[Session] = None) -> SmtpRuntimeConfig:
    timeout = max(1, int(get_settings().smtp_timeout_seconds or 10))
    host = _get_setting_value(KEY_SMTP_HOST, "", session).strip()
    raw_port = _get_setting_value(KEY_SMTP_PORT, str(DEFAULT_SMTP_PORT), session)
    port = _parse_port(raw_port, DEFAULT_SMTP_PORT)
    username = _get_setting_value(KEY_SMTP_USERNAME, "", session).strip()
    password = _get_secret_value(SECRET_SMTP_PASSWORD, "", session)
    from_email = _get_setting_value(KEY_SMTP_FROM_EMAIL, "", session).strip()
    from_name = _get_setting_value(KEY_SMTP_FROM_NAME, "", session).strip()
    use_tls = _parse_bool(_get_setting_value(KEY_SMTP_USE_TLS, "true", session), True)
    use_ssl = _parse_bool(_get_setting_value(KEY_SMTP_USE_SSL, "false", session), False)
    return SmtpRuntimeConfig(
        host=host,
        port=port,
        username=username,
        password=password,
        from_email=from_email,
        from_name=from_name,
        use_tls=use_tls,
        use_ssl=use_ssl,
        timeout_seconds=timeout,
    )


def get_effective_tmdb_api_key(session: Optional[Session] = None) -> str:
    return _get_secret_value(SECRET_TMDB_API_KEY, "", session).strip()


def is_tmdb_configured(session: Optional[Session] = None) -> bool:
    key = get_effective_tmdb_api_key(session)
    return bool(key) and key.lower() not in _TMDB_PLACEHOLDERS


def get_effective_vapid_subject(session: Optional[Session] = None) -> str:
    subj = _get_setting_value(KEY_VAPID_SUBJECT, "", session).strip()
    if subj:
        return subj
    return get_settings().app_base_url.strip().rstrip("/") or "mailto:admin@localhost"


def get_raw_vapid_subject(session: Optional[Session] = None) -> str:
    return _get_setting_value(KEY_VAPID_SUBJECT, "", session).strip()


def get_session_expire_days(session: Optional[Session] = None) -> int:
    raw = _get_setting_value(KEY_SESSION_EXPIRE_DAYS, str(DEFAULT_SESSION_EXPIRE_DAYS), session)
    try:
        days = int(raw.strip())
        if days in ALLOWED_SESSION_EXPIRE_DAYS:
            return days
    except (ValueError, TypeError):
        pass
    return DEFAULT_SESSION_EXPIRE_DAYS


def get_tokens_valid_after(session: Optional[Session] = None) -> int:
    raw = _get_setting_value(KEY_TOKENS_VALID_AFTER, "0", session)
    try:
        return max(0, int(raw.strip()))
    except (ValueError, TypeError):
        return 0


def revoke_all_sessions(session: Session) -> int:
    """Invalidate all existing JWTs by setting tokens_valid_after to current epoch seconds."""
    ts = int(time.time())
    _upsert_setting(session, KEY_TOKENS_VALID_AFTER, str(ts), utcnow())
    session.commit()
    load_runtime_settings(session)
    return ts


def get_admin_settings_snapshot(session: Session) -> Dict[str, Any]:
    """Return all admin-editable settings with secrets masked as booleans."""
    branding = get_effective_branding(session)
    smtp = get_effective_smtp(session)
    tmdb_key = get_effective_tmdb_api_key(session)
    return {
        "sidebar_heading": branding["sidebar_heading"],
        "movie_list_heading": branding["movie_list_heading"],
        "sidebar_logo_url": branding["sidebar_logo_url"],
        "smtp_host": smtp.host,
        "smtp_port": smtp.port,
        "smtp_username": smtp.username,
        "smtp_password_set": bool(smtp.password),
        "smtp_from_email": smtp.from_email,
        "smtp_from_name": smtp.from_name,
        "smtp_use_tls": smtp.use_tls,
        "smtp_use_ssl": smtp.use_ssl,
        "smtp_configured": smtp.configured,
        "tmdb_api_key_set": bool(tmdb_key) and tmdb_key.lower() not in _TMDB_PLACEHOLDERS,
        "tmdb_configured": is_tmdb_configured(session),
        "vapid_subject": get_raw_vapid_subject(session),
        "session_expire_days": get_session_expire_days(session),
    }


def save_admin_settings(session: Session, updates: Dict[str, Any]) -> Dict[str, Any]:
    """Persist validated admin settings updates into Postgres and refresh cache."""
    now = utcnow()

    text_map = {
        "sidebar_heading": (KEY_SIDEBAR_HEADING, True),
        "movie_list_heading": (KEY_MOVIE_LIST_HEADING, True),
        "sidebar_logo_url": (KEY_SIDEBAR_LOGO_URL, True),
        "smtp_host": (KEY_SMTP_HOST, True),
        "smtp_username": (KEY_SMTP_USERNAME, True),
        "smtp_from_email": (KEY_SMTP_FROM_EMAIL, True),
        "smtp_from_name": (KEY_SMTP_FROM_NAME, True),
        "vapid_subject": (KEY_VAPID_SUBJECT, True),
    }

    for field, (key, strip_val) in text_map.items():
        if field in updates and updates[field] is not None:
            raw = str(updates[field])
            val = raw.strip() if strip_val else raw
            _upsert_setting(session, key, val, now)

    if "smtp_port" in updates and updates["smtp_port"] is not None:
        _upsert_setting(session, KEY_SMTP_PORT, str(int(updates["smtp_port"])), now)

    if "smtp_use_tls" in updates and updates["smtp_use_tls"] is not None:
        _upsert_setting(session, KEY_SMTP_USE_TLS, "true" if updates["smtp_use_tls"] else "false", now)

    if "smtp_use_ssl" in updates and updates["smtp_use_ssl"] is not None:
        _upsert_setting(session, KEY_SMTP_USE_SSL, "true" if updates["smtp_use_ssl"] else "false", now)

    if "session_expire_days" in updates and updates["session_expire_days"] is not None:
        days = int(updates["session_expire_days"])
        if days not in ALLOWED_SESSION_EXPIRE_DAYS:
            raise ValueError(f"Session expiry must be one of {sorted(ALLOWED_SESSION_EXPIRE_DAYS)} days.")
        _upsert_setting(session, KEY_SESSION_EXPIRE_DAYS, str(days), now)

    # Secrets: only overwrite when non-empty string provided, or clear explicitly
    if updates.get("clear_smtp_password"):
        _upsert_secret(session, SECRET_SMTP_PASSWORD, "", now)
    elif updates.get("smtp_password") is not None and updates["smtp_password"] != "":
        _upsert_secret(session, SECRET_SMTP_PASSWORD, str(updates["smtp_password"]), now)

    if updates.get("clear_tmdb_api_key"):
        _upsert_secret(session, SECRET_TMDB_API_KEY, "", now)
    elif updates.get("tmdb_api_key") is not None and updates["tmdb_api_key"] != "":
        _upsert_secret(session, SECRET_TMDB_API_KEY, str(updates["tmdb_api_key"]).strip(), now)

    session.commit()
    load_runtime_settings(session)
    return get_admin_settings_snapshot(session)

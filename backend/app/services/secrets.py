"""Auto-generated persistent server secrets (SECRET_KEY and VAPID keys).

Environment variables always take precedence when set to a non-placeholder value.
Otherwise keys are generated once, stored in the `app_secrets` Postgres table,
and reused across restarts and upgrades.
"""
import base64
import logging
import secrets
from threading import Lock
from typing import Optional, Tuple

from sqlmodel import Session

from app.core.config import get_settings
from app.models import AppSecret, utcnow

logger = logging.getLogger(__name__)

_PLACEHOLDER_SECRET_KEYS = {
    "",
    "dev-only-insecure-secret-key-change-in-production",
    "change_this_to_a_long_random_secret_key",
}

_lock = Lock()
_cached_secret_key: Optional[str] = None
_cached_vapid_pair: Optional[Tuple[str, str]] = None


def _env_secret_key() -> Optional[str]:
    raw = (get_settings().secret_key or "").strip()
    if raw and raw not in _PLACEHOLDER_SECRET_KEYS:
        return raw
    return None


def _env_vapid_pair() -> Optional[Tuple[str, str]]:
    settings = get_settings()
    pub = (settings.vapid_public_key or "").strip()
    priv = (settings.vapid_private_key or "").strip()
    if pub and priv:
        return (pub, priv)
    return None


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _generate_vapid_pair() -> Optional[Tuple[str, str]]:
    """Generate a URL-safe base64 VAPID EC P-256 key pair compatible with pywebpush & browsers."""
    try:
        from cryptography.hazmat.primitives import serialization
        from py_vapid import Vapid  # type: ignore[import-untyped]
    except ImportError:
        logger.warning("py_vapid/cryptography not installed; skipping VAPID key auto-generation.")
        return None

    v = Vapid()
    v.generate_keys()
    raw_pub = v.public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    raw_priv = v.private_key.private_numbers().private_value.to_bytes(32, byteorder="big")
    return (_b64url(raw_pub), _b64url(raw_priv))


def get_secret_key() -> str:
    """Return the active JWT signing key (env override, cached DB key, or dev fallback)."""
    env_key = _env_secret_key()
    if env_key:
        return env_key
    if _cached_secret_key:
        return _cached_secret_key
    return get_settings().secret_key or "dev-only-insecure-secret-key-change-in-production"


def get_or_create_secret_key(session: Session) -> str:
    """Resolve SECRET_KEY from env, or load/create it in `app_secrets`."""
    global _cached_secret_key

    env_key = _env_secret_key()
    if env_key:
        _cached_secret_key = env_key
        return env_key

    with _lock:
        row = session.get(AppSecret, "secret_key")
        if row and row.value:
            _cached_secret_key = row.value
            return row.value

        generated = secrets.token_hex(32)
        now = utcnow()
        session.add(AppSecret(key="secret_key", value=generated, created_at=now, updated_at=now))
        session.commit()
        _cached_secret_key = generated
        logger.info("Generated and persisted a new SECRET_KEY in the database.")
        return generated


def get_or_create_vapid_keys(session: Session) -> Tuple[Optional[str], Optional[str]]:
    """Resolve VAPID (public_key, private_key) from env, or load/create them in `app_secrets`."""
    global _cached_vapid_pair

    env_pair = _env_vapid_pair()
    if env_pair:
        _cached_vapid_pair = env_pair
        return env_pair

    with _lock:
        pub_row = session.get(AppSecret, "vapid_public_key")
        priv_row = session.get(AppSecret, "vapid_private_key")
        if pub_row and priv_row and pub_row.value and priv_row.value:
            _cached_vapid_pair = (pub_row.value, priv_row.value)
            return _cached_vapid_pair

        pair = _generate_vapid_pair()
        if not pair:
            return (None, None)

        pub_key, priv_key = pair
        now = utcnow()
        if pub_row:
            pub_row.value = pub_key
            pub_row.updated_at = now
            session.add(pub_row)
        else:
            session.add(AppSecret(key="vapid_public_key", value=pub_key, created_at=now, updated_at=now))

        if priv_row:
            priv_row.value = priv_key
            priv_row.updated_at = now
            session.add(priv_row)
        else:
            session.add(AppSecret(key="vapid_private_key", value=priv_key, created_at=now, updated_at=now))

        session.commit()
        _cached_vapid_pair = pair
        logger.info("Generated and persisted new VAPID keys in the database.")
        return pair


def init_app_secrets(session: Session) -> None:
    """Warm/generate persisted server secrets during application startup."""
    get_or_create_secret_key(session)
    get_or_create_vapid_keys(session)


def reset_secret_caches() -> None:
    """Clear in-memory caches (used by tests)."""
    global _cached_secret_key, _cached_vapid_pair
    with _lock:
        _cached_secret_key = None
        _cached_vapid_pair = None

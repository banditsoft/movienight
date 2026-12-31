"""Shared helpers for user avatar colors, presence, and movie serialization."""
from datetime import datetime, timedelta
import json
from typing import List, Optional

from app.core.config import get_settings
from app.models import User, utcnow
from app.schemas import UserBrief

AVATAR_PALETTE = [
    "#7c3aed",  # violet
    "#22c55e",  # green
    "#3b82f6",  # blue
    "#06b6d4",  # cyan
    "#ec4899",  # pink
    "#f59e0b",  # amber
    "#6366f1",  # indigo
    "#10b981",  # emerald
]


def pick_avatar_color(seed: str) -> str:
    idx = sum(ord(ch) for ch in seed) % len(AVATAR_PALETTE)
    return AVATAR_PALETTE[idx]


def is_user_online(last_seen_at: Optional[datetime]) -> bool:
    if last_seen_at is None:
        return False
    settings = get_settings()
    cutoff = utcnow() - timedelta(minutes=settings.online_window_minutes)
    return last_seen_at >= cutoff


def user_to_brief(user: User) -> UserBrief:
    return UserBrief(
        id=user.id,  # type: ignore[arg-type]
        display_name=user.display_name,
        avatar_color=user.avatar_color,
        is_admin=user.is_admin,
        is_online=is_user_online(user.last_seen_at),
    )


def deleted_user_brief() -> UserBrief:
    return UserBrief(
        id=0,
        display_name="Deleted User",
        avatar_color="#64748b",
        is_admin=False,
        is_online=False,
    )


def parse_genres(genres_json: Optional[str]) -> List[str]:
    if not genres_json:
        return []
    try:
        data = json.loads(genres_json)
        if isinstance(data, list):
            return [str(g) for g in data if g]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def dump_genres(genres: Optional[List[str]]) -> Optional[str]:
    if not genres:
        return None
    cleaned = [g.strip() for g in genres if g and g.strip()]
    return json.dumps(cleaned) if cleaned else None


def extract_year(release_date: Optional[str]) -> Optional[int]:
    if not release_date or len(release_date) < 4:
        return None
    try:
        return int(release_date[:4])
    except ValueError:
        return None

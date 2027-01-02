"""JSON database backup and restore service (works on PostgreSQL and SQLite)."""
from datetime import datetime, timezone
import json
import logging
from typing import Any, Dict, List, Tuple, Type

from sqlalchemy import DateTime, delete, insert, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlmodel import Session, SQLModel, select

from app.models import (
    AppSecret,
    AppSetting,
    Group,
    GroupMember,
    Invite,
    Movie,
    Notification,
    PasswordResetToken,
    PickerNomination,
    PickerRound,
    PushSubscription,
    Rating,
    Review,
    SkipLog,
    User,
    UserSettings,
    WatchStatus,
    utcnow,
)
from app.services.helpers import dump_genres, extract_year, parse_genres
from app.services.runtime_settings import (
    EXCLUDED_BACKUP_SECRET_KEYS,
    load_runtime_settings,
    reset_runtime_settings_cache,
)
from app.services.secrets import init_app_secrets, reset_secret_caches

logger = logging.getLogger(__name__)

BACKUP_FORMAT = "movienight-backup"
BACKUP_SCHEMA_VERSION = 2
SUPPORTED_BACKUP_SCHEMA_VERSIONS = {1, 2}
MOVIES_EXPORT_FORMAT = "movienight-movies"
MOVIES_EXPORT_SCHEMA_VERSION = 1
MAX_BACKUP_BYTES = 25 * 1024 * 1024  # 25 MB

# Ordered parent-before-child so inserts satisfy foreign keys; deletes run in reverse.
BACKUP_MODELS: List[Type[SQLModel]] = [
    User,
    Group,
    GroupMember,
    UserSettings,
    Invite,
    PasswordResetToken,
    Movie,
    WatchStatus,
    Rating,
    Review,
    SkipLog,
    Notification,
    PushSubscription,
    AppSecret,
    AppSetting,
    PickerRound,
    PickerNomination,
]

_MODELS_BY_NAME: Dict[str, Type[SQLModel]] = {
    model.__tablename__: model for model in BACKUP_MODELS  # type: ignore[misc]
}


class BackupValidationError(ValueError):
    """Raised when an uploaded backup file fails format or schema validation."""


def _serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value.isoformat() + "Z"
    return value


def _parse_datetime(value: Any, field_name: str, table_name: str) -> datetime:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).replace(tzinfo=None) if value.tzinfo else value
    if not isinstance(value, str):
        raise BackupValidationError(f"Invalid datetime value for '{table_name}.{field_name}'")
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise BackupValidationError(
            f"Invalid ISO datetime for '{table_name}.{field_name}': {value!r}"
        ) from exc
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def export_backup(session: Session) -> Dict[str, Any]:
    """Serialize all application tables into a versioned JSON-compatible dictionary."""
    tables_data: Dict[str, List[Dict[str, Any]]] = {}

    for model in BACKUP_MODELS:
        table = model.__table__  # type: ignore[attr-defined]
        col_names = [col.name for col in table.columns]
        rows = session.exec(select(model)).all()
        if model is AppSecret:
            rows = [row for row in rows if row.key not in EXCLUDED_BACKUP_SECRET_KEYS]
        tables_data[table.name] = [
            {name: _serialize_value(getattr(row, name)) for name in col_names}
            for row in rows
        ]

    return {
        "format": BACKUP_FORMAT,
        "schema_version": BACKUP_SCHEMA_VERSION,
        "exported_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "tables": tables_data,
    }


def export_backup_bytes(session: Session) -> bytes:
    """Return formatted UTF-8 JSON bytes for download."""
    payload = export_backup(session)
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def parse_backup_bytes(raw_bytes: bytes) -> Dict[str, Any]:
    """Decode and parse uploaded JSON backup bytes."""
    if not raw_bytes:
        raise BackupValidationError("Backup file is empty.")
    try:
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BackupValidationError("Backup file must be valid UTF-8 JSON.") from exc
    if not isinstance(payload, dict):
        raise BackupValidationError("Backup file must contain a JSON object at the top level.")
    return payload


def _upgrade_v1_tables(tables: Dict[str, Any]) -> Dict[str, Any]:
    """Migrate a schema_version=1 backup's tables into v2 multi-group shape in memory."""
    upgraded = {k: list(v) if isinstance(v, list) else v for k, v in tables.items()}
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    app_settings_map: Dict[str, str] = {}
    for row in upgraded.get("app_settings", []) if isinstance(upgraded.get("app_settings"), list) else []:
        if isinstance(row, dict) and isinstance(row.get("key"), str) and isinstance(row.get("value"), str):
            app_settings_map[row["key"]] = row["value"]

    default_name = (app_settings_map.get("branding.sidebar_heading") or "Movie Night").strip()[:100] or "Movie Night"
    default_heading = (app_settings_map.get("branding.movie_list_heading") or "Shared Movie List").strip()[:100] or "Shared Movie List"
    default_logo = (app_settings_map.get("branding.sidebar_logo_url") or "").strip()[:255]
    try:
        max_noms = max(1, min(5, int(app_settings_map.get("picker_max_nominations", "1"))))
    except (ValueError, TypeError):
        max_noms = 1

    users_rows = upgraded.get("users") if isinstance(upgraded.get("users"), list) else []
    admin_uid = None
    for u in users_rows:
        if isinstance(u, dict) and u.get("is_admin") is True and u.get("id") is not None:
            admin_uid = u["id"]
            break
    if admin_uid is None and users_rows and isinstance(users_rows[0], dict):
        admin_uid = users_rows[0].get("id")

    if not upgraded.get("groups"):
        upgraded["groups"] = [
            {
                "id": 1,
                "name": default_name,
                "movie_list_heading": default_heading,
                "logo_url": default_logo,
                "picker_max_nominations": max_noms,
                "created_by_user_id": admin_uid,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
        ]

    if not upgraded.get("group_members"):
        upgraded["group_members"] = [
            {
                "id": idx + 1,
                "group_id": 1,
                "user_id": u["id"],
                "is_admin": bool(u.get("is_admin", False)),
                "joined_at": u.get("created_at") or now_iso,
            }
            for idx, u in enumerate(users_rows)
            if isinstance(u, dict) and u.get("id") is not None
        ]

    for tbl in ("movies", "invites", "picker_rounds", "notifications"):
        raw = upgraded.get(tbl)
        if isinstance(raw, list):
            upgraded[tbl] = [
                {**row, "group_id": row.get("group_id", 1)} if isinstance(row, dict) else row
                for row in raw
            ]

    return upgraded


def _validate_and_prepare_rows(payload: Dict[str, Any]) -> Tuple[List[Tuple[Type[SQLModel], List[Dict[str, Any]]]], Dict[str, int]]:
    if payload.get("format") != BACKUP_FORMAT:
        raise BackupValidationError(
            f"Unsupported backup format. Expected '{BACKUP_FORMAT}'."
        )
    schema_version = payload.get("schema_version")
    if schema_version not in SUPPORTED_BACKUP_SCHEMA_VERSIONS:
        raise BackupValidationError(
            f"Unsupported backup schema version: {schema_version!r}. "
            f"Expected {BACKUP_SCHEMA_VERSION} (or legacy v1)."
        )

    tables = payload.get("tables")
    if not isinstance(tables, dict):
        raise BackupValidationError("Backup file is missing a valid 'tables' object.")

    unknown_tables = sorted(set(tables.keys()) - set(_MODELS_BY_NAME.keys()))
    if unknown_tables:
        raise BackupValidationError(
            f"Backup contains unknown table(s): {', '.join(unknown_tables)}"
        )

    if schema_version == 1:
        tables = _upgrade_v1_tables(tables)

    users_rows = tables.get("users")
    if not isinstance(users_rows, list) or len(users_rows) == 0:
        raise BackupValidationError("Backup must contain at least one user in 'users'.")

    has_active_admin = any(
        isinstance(u, dict) and u.get("is_admin") is True and u.get("is_active", True) is True
        for u in users_rows
    )
    if not has_active_admin:
        raise BackupValidationError("Backup must contain at least one active admin user.")

    prepared: List[Tuple[Type[SQLModel], List[Dict[str, Any]]]] = []
    counts: Dict[str, int] = {}

    for model in BACKUP_MODELS:
        table = model.__table__  # type: ignore[attr-defined]
        table_name = table.name
        raw_rows = tables.get(table_name, [])
        if not isinstance(raw_rows, list):
            raise BackupValidationError(f"Table '{table_name}' must be a JSON array.")

        columns = {col.name: col for col in table.columns}
        allowed_cols = set(columns.keys())
        cleaned_rows: List[Dict[str, Any]] = []

        for idx, raw_row in enumerate(raw_rows):
            if not isinstance(raw_row, dict):
                raise BackupValidationError(
                    f"Row {idx} in table '{table_name}' must be a JSON object."
                )
            extra_cols = sorted(set(raw_row.keys()) - allowed_cols)
            if extra_cols:
                raise BackupValidationError(
                    f"Row {idx} in table '{table_name}' has unknown column(s): {', '.join(extra_cols)}"
                )

            cleaned: Dict[str, Any] = {}
            for col_name, col in columns.items():
                if col_name not in raw_row:
                    if not col.nullable and col.default is None and not col.primary_key:
                        raise BackupValidationError(
                            f"Row {idx} in table '{table_name}' is missing required field '{col_name}'."
                        )
                    continue
                val = raw_row[col_name]
                if val is not None and isinstance(col.type, DateTime):
                    val = _parse_datetime(val, col_name, table_name)
                cleaned[col_name] = val
            cleaned_rows.append(cleaned)

        prepared.append((model, cleaned_rows))
        counts[table_name] = len(cleaned_rows)

    return prepared, counts


def _reset_postgres_sequences(session: Session) -> None:
    bind = session.get_bind()
    if bind is None or bind.dialect.name != "postgresql":
        return

    for model in BACKUP_MODELS:
        table = model.__table__  # type: ignore[attr-defined]
        if "id" not in table.columns:
            continue
        table_name = table.name
        # table_name comes exclusively from the hardcoded BACKUP_MODELS list.
        session.execute(
            text(
                f"SELECT setval("
                f"pg_get_serial_sequence('{table_name}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table_name}), 1), "
                f"(SELECT COUNT(*) > 0 FROM {table_name})"
                f")"
            )
        )


def restore_backup(session: Session, payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and atomically replace all database tables from a backup payload."""
    prepared, counts = _validate_and_prepare_rows(payload)

    try:
        # Clear child tables before parents to satisfy foreign key constraints.
        for model in reversed(BACKUP_MODELS):
            session.execute(delete(model))
        session.flush()

        for model, rows in prepared:
            if rows:
                session.execute(insert(model.__table__), rows)  # type: ignore[attr-defined]
        session.flush()

        _reset_postgres_sequences(session)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        logger.warning("Backup restore failed integrity check: %s", exc)
        raise BackupValidationError(
            "Backup data failed database integrity checks (e.g. broken reference or duplicate value)."
        ) from exc
    except SQLAlchemyError as exc:
        session.rollback()
        logger.exception("Backup restore failed due to database error")
        raise BackupValidationError("Database error while restoring backup.") from exc

    # Refresh in-memory SECRET_KEY / VAPID / runtime settings caches.
    reset_secret_caches()
    init_app_secrets(session)
    reset_runtime_settings_cache()
    load_runtime_settings(session)

    return {
        "counts": counts,
        "total_rows": sum(counts.values()),
    }


def _normalize_title(title: str) -> str:
    return title.strip().lower()


def export_movies(session: Session, group_id: int) -> Dict[str, Any]:
    """Serialize a group's movie list into a portable JSON-compatible dictionary."""
    movies = session.exec(
        select(Movie)
        .where(Movie.group_id == group_id)
        .order_by(Movie.created_at.asc(), Movie.id.asc())
    ).all()
    items = [
        {
            "title": movie.title,
            "original_title": movie.original_title,
            "release_year": movie.release_year,
            "release_date": movie.release_date,
            "overview": movie.overview,
            "poster_url": movie.poster_url,
            "backdrop_url": movie.backdrop_url,
            "genres": parse_genres(movie.genres),
            "runtime": movie.runtime,
            "tmdb_id": movie.tmdb_id,
            "imdb_id": movie.imdb_id,
            "tmdb_rating": movie.tmdb_rating,
        }
        for movie in movies
    ]
    return {
        "format": MOVIES_EXPORT_FORMAT,
        "schema_version": MOVIES_EXPORT_SCHEMA_VERSION,
        "exported_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "movies": items,
    }


def export_movies_bytes(session: Session, group_id: int) -> bytes:
    """Return formatted UTF-8 JSON bytes for movie list download."""
    payload = export_movies(session, group_id)
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def _clean_optional_str(raw: Dict[str, Any], field: str, idx: int, max_len: int | None = None) -> str | None:
    val = raw.get(field)
    if val is None:
        return None
    if not isinstance(val, str):
        raise BackupValidationError(f"Movie at index {idx} has invalid '{field}' (expected string).")
    cleaned = val.strip()
    if not cleaned:
        return None
    if max_len is not None and len(cleaned) > max_len:
        raise BackupValidationError(f"Movie at index {idx} has '{field}' exceeding {max_len} characters.")
    return cleaned


def _clean_optional_int(raw: Dict[str, Any], field: str, idx: int) -> int | None:
    val = raw.get(field)
    if val is None:
        return None
    if isinstance(val, bool) or not isinstance(val, int):
        raise BackupValidationError(f"Movie at index {idx} has invalid '{field}' (expected integer).")
    return val


def _clean_optional_float(raw: Dict[str, Any], field: str, idx: int) -> float | None:
    val = raw.get(field)
    if val is None:
        return None
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise BackupValidationError(f"Movie at index {idx} has invalid '{field}' (expected number).")
    return float(val)


def _clean_genres(raw: Dict[str, Any], idx: int) -> str | None:
    val = raw.get("genres")
    if val is None:
        return None
    if isinstance(val, list):
        if not all(isinstance(g, str) for g in val):
            raise BackupValidationError(f"Movie at index {idx} has invalid 'genres' (expected list of strings).")
        return dump_genres(val)
    if isinstance(val, str):
        return dump_genres(parse_genres(val))
    raise BackupValidationError(f"Movie at index {idx} has invalid 'genres' (expected list of strings).")


def import_movies(session: Session, payload: Dict[str, Any], admin_user: User, group_id: int) -> Dict[str, Any]:
    """Import movies from a portable movie list JSON file into a group, skipping duplicates."""
    if payload.get("format") != MOVIES_EXPORT_FORMAT:
        raise BackupValidationError(
            f"Unsupported movie list format. Expected '{MOVIES_EXPORT_FORMAT}'."
        )
    if payload.get("schema_version") != MOVIES_EXPORT_SCHEMA_VERSION:
        raise BackupValidationError(
            f"Unsupported movie list schema version: {payload.get('schema_version')!r}. "
            f"Expected {MOVIES_EXPORT_SCHEMA_VERSION}."
        )

    raw_movies = payload.get("movies")
    if not isinstance(raw_movies, list):
        raise BackupValidationError("Movie list file is missing a valid 'movies' array.")

    # Validate all entries before inserting anything.
    cleaned_entries: List[Dict[str, Any]] = []
    for idx, raw in enumerate(raw_movies):
        if not isinstance(raw, dict):
            raise BackupValidationError(f"Movie at index {idx} must be a JSON object.")
        raw_title = raw.get("title")
        if not isinstance(raw_title, str) or not raw_title.strip():
            raise BackupValidationError(f"Movie at index {idx} is missing a valid 'title'.")
        title = raw_title.strip()
        if len(title) > 255:
            raise BackupValidationError(f"Movie at index {idx} has 'title' exceeding 255 characters.")

        release_date = _clean_optional_str(raw, "release_date", idx, max_len=10)
        release_year = _clean_optional_int(raw, "release_year", idx)
        if release_year is None:
            release_year = extract_year(release_date)

        cleaned_entries.append(
            {
                "title": title,
                "original_title": _clean_optional_str(raw, "original_title", idx, max_len=255),
                "release_year": release_year,
                "release_date": release_date,
                "overview": _clean_optional_str(raw, "overview", idx),
                "poster_url": _clean_optional_str(raw, "poster_url", idx, max_len=500),
                "backdrop_url": _clean_optional_str(raw, "backdrop_url", idx, max_len=500),
                "genres": _clean_genres(raw, idx),
                "runtime": _clean_optional_int(raw, "runtime", idx),
                "tmdb_id": _clean_optional_int(raw, "tmdb_id", idx),
                "imdb_id": _clean_optional_str(raw, "imdb_id", idx, max_len=20),
                "tmdb_rating": _clean_optional_float(raw, "tmdb_rating", idx),
            }
        )

    existing_movies = session.exec(select(Movie).where(Movie.group_id == group_id)).all()
    seen_titles = {_normalize_title(m.title) for m in existing_movies if m.title}
    seen_tmdb_ids = {m.tmdb_id for m in existing_movies if m.tmdb_id is not None}
    seen_imdb_ids = {m.imdb_id for m in existing_movies if m.imdb_id is not None}

    now = utcnow()
    to_add: List[Movie] = []
    skipped_titles: List[str] = []

    for entry in cleaned_entries:
        norm_title = _normalize_title(entry["title"])
        tmdb_id = entry["tmdb_id"]
        imdb_id = entry["imdb_id"]

        if (
            norm_title in seen_titles
            or (tmdb_id is not None and tmdb_id in seen_tmdb_ids)
            or (imdb_id is not None and imdb_id in seen_imdb_ids)
        ):
            skipped_titles.append(entry["title"])
            continue

        seen_titles.add(norm_title)
        if tmdb_id is not None:
            seen_tmdb_ids.add(tmdb_id)
        if imdb_id is not None:
            seen_imdb_ids.add(imdb_id)

        to_add.append(
            Movie(
                **entry,
                group_id=group_id,
                added_by_user_id=admin_user.id,
                created_at=now,
                updated_at=now,
            )
        )

    try:
        if to_add:
            session.add_all(to_add)
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        logger.warning("Movie list import failed integrity check: %s", exc)
        raise BackupValidationError(
            "Movie list import failed database integrity checks (e.g. duplicate ID)."
        ) from exc
    except SQLAlchemyError as exc:
        session.rollback()
        logger.exception("Movie list import failed due to database error")
        raise BackupValidationError("Database error while importing movie list.") from exc

    return {
        "imported_count": len(to_add),
        "skipped_count": len(skipped_titles),
        "total_in_file": len(cleaned_entries),
        "skipped_titles": skipped_titles,
    }

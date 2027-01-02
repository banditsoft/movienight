"""Add multi-group (multi-tenant) support with automatic default-group backfill.

Revision ID: 008_multi_group
Revises: 007_nullable_owner_fks
Create Date: 2027-01-02
"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "008_multi_group"
down_revision: Union[str, None] = "007_nullable_owner_fks"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _coerce_dt(val, fallback: datetime) -> datetime:
    if isinstance(val, datetime):
        return val
    if isinstance(val, str):
        try:
            return datetime.fromisoformat(val.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return fallback
    return fallback


def _get_app_setting(conn: sa.Connection, key: str, default: str) -> str:
    row = conn.execute(
        sa.text("SELECT value FROM app_settings WHERE key = :k"),
        {"k": key},
    ).fetchone()
    if row and row[0] is not None:
        val = str(row[0]).strip()
        if val:
            return val
    return default


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)

    # 1. Create groups and group_members tables
    op.create_table(
        "groups",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("movie_list_heading", sa.String(length=100), nullable=False, server_default="Shared Movie List"),
        sa.Column("logo_url", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("picker_max_nominations", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_groups_name", "groups", ["name"], unique=False)
    op.create_index("ix_groups_created_by_user_id", "groups", ["created_by_user_id"], unique=False)

    op.create_table(
        "group_members",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("joined_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("group_id", "user_id", name="uq_group_member"),
    )
    op.create_index("ix_group_members_group_id", "group_members", ["group_id"], unique=False)
    op.create_index("ix_group_members_user_id", "group_members", ["user_id"], unique=False)

    # 2. Add nullable group_id columns to scoped tables
    op.add_column("movies", sa.Column("group_id", sa.Integer(), nullable=True))
    op.add_column("invites", sa.Column("group_id", sa.Integer(), nullable=True))
    op.add_column("picker_rounds", sa.Column("group_id", sa.Integer(), nullable=True))
    op.add_column("notifications", sa.Column("group_id", sa.Integer(), nullable=True))

    # 3. Backfill existing data into a default group if any data exists
    has_existing = any(
        conn.execute(sa.text(f"SELECT 1 FROM {tbl} LIMIT 1")).fetchone() is not None
        for tbl in ("users", "movies", "invites", "picker_rounds", "notifications")
    )
    if has_existing:
        now = _utcnow()
        default_name = _get_app_setting(conn, "branding.sidebar_heading", "Movie Night")[:100]
        default_heading = _get_app_setting(conn, "branding.movie_list_heading", "Shared Movie List")[:100]
        default_logo = _get_app_setting(conn, "branding.sidebar_logo_url", "")[:255]
        raw_max_noms = _get_app_setting(conn, "picker_max_nominations", "1")
        try:
            max_noms = max(1, min(5, int(raw_max_noms)))
        except (TypeError, ValueError):
            max_noms = 1

        admin_row = conn.execute(
            sa.text("SELECT id FROM users ORDER BY is_admin DESC, id ASC LIMIT 1")
        ).fetchone()
        creator_id = int(admin_row[0]) if admin_row else None

        groups_tbl = sa.table(
            "groups",
            sa.column("id", sa.Integer),
            sa.column("name", sa.String),
            sa.column("movie_list_heading", sa.String),
            sa.column("logo_url", sa.String),
            sa.column("picker_max_nominations", sa.Integer),
            sa.column("created_by_user_id", sa.Integer),
            sa.column("created_at", sa.DateTime),
            sa.column("updated_at", sa.DateTime),
        )
        conn.execute(
            groups_tbl.insert().values(
                name=default_name,
                movie_list_heading=default_heading,
                logo_url=default_logo,
                picker_max_nominations=max_noms,
                created_by_user_id=creator_id,
                created_at=now,
                updated_at=now,
            )
        )
        default_group_id = int(conn.execute(sa.text("SELECT MAX(id) FROM groups")).scalar_one())

        users_rows = conn.execute(
            sa.text("SELECT id, is_admin, created_at FROM users ORDER BY id ASC")
        ).fetchall()
        if users_rows:
            members_tbl = sa.table(
                "group_members",
                sa.column("group_id", sa.Integer),
                sa.column("user_id", sa.Integer),
                sa.column("is_admin", sa.Boolean),
                sa.column("joined_at", sa.DateTime),
            )
            conn.execute(
                members_tbl.insert(),
                [
                    {
                        "group_id": default_group_id,
                        "user_id": int(r[0]),
                        "is_admin": bool(r[1]),
                        "joined_at": _coerce_dt(r[2], now),
                    }
                    for r in users_rows
                ],
            )

        for tbl in ("movies", "invites", "picker_rounds", "notifications"):
            conn.execute(
                sa.text(f"UPDATE {tbl} SET group_id = :gid WHERE group_id IS NULL"),
                {"gid": default_group_id},
            )

    # 4. Enforce NOT NULL, FKs, indexes, and per-group movie unique constraints
    existing_movie_uqs = {uq["name"] for uq in inspector.get_unique_constraints("movies") if uq.get("name")}
    existing_movie_idxs = {idx["name"]: idx for idx in inspector.get_indexes("movies") if idx.get("name")}

    # Drop unique index on movies.tmdb_id outside batch if present
    if "ix_movies_tmdb_id" in existing_movie_idxs and existing_movie_idxs["ix_movies_tmdb_id"].get("unique"):
        op.drop_index("ix_movies_tmdb_id", table_name="movies")

    with op.batch_alter_table("movies") as batch_op:
        if "uq_movies_tmdb_id" in existing_movie_uqs:
            batch_op.drop_constraint("uq_movies_tmdb_id", type_="unique")
        if "uq_movies_imdb_id" in existing_movie_uqs:
            batch_op.drop_constraint("uq_movies_imdb_id", type_="unique")
        batch_op.alter_column("group_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key("fk_movies_group_id", "groups", ["group_id"], ["id"], ondelete="CASCADE")
        batch_op.create_unique_constraint("uq_movie_group_tmdb", ["group_id", "tmdb_id"])
        batch_op.create_unique_constraint("uq_movie_group_imdb", ["group_id", "imdb_id"])

    # Recreate non-unique tmdb_id index and add group_id index
    if "ix_movies_tmdb_id" not in existing_movie_idxs or existing_movie_idxs["ix_movies_tmdb_id"].get("unique"):
        op.create_index("ix_movies_tmdb_id", "movies", ["tmdb_id"], unique=False)
    op.create_index("ix_movies_group_id", "movies", ["group_id"], unique=False)

    with op.batch_alter_table("invites") as batch_op:
        batch_op.alter_column("group_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key("fk_invites_group_id", "groups", ["group_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_invites_group_id", "invites", ["group_id"], unique=False)

    with op.batch_alter_table("picker_rounds") as batch_op:
        batch_op.alter_column("group_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_foreign_key("fk_picker_rounds_group_id", "groups", ["group_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_picker_rounds_group_id", "picker_rounds", ["group_id"], unique=False)

    with op.batch_alter_table("notifications") as batch_op:
        batch_op.create_foreign_key("fk_notifications_group_id", "groups", ["group_id"], ["id"], ondelete="CASCADE")
    op.create_index("ix_notifications_group_id", "notifications", ["group_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_notifications_group_id", table_name="notifications")
    with op.batch_alter_table("notifications") as batch_op:
        batch_op.drop_constraint("fk_notifications_group_id", type_="foreignkey")
        batch_op.drop_column("group_id")

    op.drop_index("ix_picker_rounds_group_id", table_name="picker_rounds")
    with op.batch_alter_table("picker_rounds") as batch_op:
        batch_op.drop_constraint("fk_picker_rounds_group_id", type_="foreignkey")
        batch_op.drop_column("group_id")

    op.drop_index("ix_invites_group_id", table_name="invites")
    with op.batch_alter_table("invites") as batch_op:
        batch_op.drop_constraint("fk_invites_group_id", type_="foreignkey")
        batch_op.drop_column("group_id")

    op.drop_index("ix_movies_group_id", table_name="movies")
    op.drop_index("ix_movies_tmdb_id", table_name="movies")
    with op.batch_alter_table("movies") as batch_op:
        batch_op.drop_constraint("uq_movie_group_tmdb", type_="unique")
        batch_op.drop_constraint("uq_movie_group_imdb", type_="unique")
        batch_op.drop_constraint("fk_movies_group_id", type_="foreignkey")
        batch_op.drop_column("group_id")
        batch_op.create_unique_constraint("uq_movies_tmdb_id", ["tmdb_id"])
        batch_op.create_unique_constraint("uq_movies_imdb_id", ["imdb_id"])
    op.create_index("ix_movies_tmdb_id", "movies", ["tmdb_id"], unique=True)

    op.drop_index("ix_group_members_user_id", table_name="group_members")
    op.drop_index("ix_group_members_group_id", table_name="group_members")
    op.drop_table("group_members")

    op.drop_index("ix_groups_created_by_user_id", table_name="groups")
    op.drop_index("ix_groups_name", table_name="groups")
    op.drop_table("groups")

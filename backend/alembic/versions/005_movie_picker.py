"""Add app_settings, picker_rounds, and picker_nominations tables.

Revision ID: 005_movie_picker
Revises: 004_app_secrets
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "005_movie_picker"
down_revision: Union[str, None] = "004_app_secrets"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "app_settings",
        sa.Column("key", sa.String(length=64), primary_key=True, nullable=False),
        sa.Column("value", sa.String(length=255), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )

    op.create_table(
        "picker_rounds",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="open"),
        sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("max_nominations", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("participants_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("winner_movie_id", sa.Integer(), sa.ForeignKey("movies.id"), nullable=True),
        sa.Column("winner_nominated_by_user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("winner_index", sa.Integer(), nullable=True),
        sa.Column("spin_started_at", sa.DateTime(), nullable=True),
        sa.Column("spin_duration_ms", sa.Integer(), nullable=False, server_default="4500"),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_picker_rounds_status", "picker_rounds", ["status"])
    op.create_index("ix_picker_rounds_created_by_user_id", "picker_rounds", ["created_by_user_id"])
    op.create_index("ix_picker_rounds_winner_movie_id", "picker_rounds", ["winner_movie_id"])
    op.create_index("ix_picker_rounds_completed_at", "picker_rounds", ["completed_at"])
    op.create_index("ix_picker_rounds_created_at", "picker_rounds", ["created_at"])

    op.create_table(
        "picker_nominations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column("round_id", sa.Integer(), sa.ForeignKey("picker_rounds.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("movie_id", sa.Integer(), sa.ForeignKey("movies.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("round_id", "user_id", "movie_id", name="uq_picker_nom_round_user_movie"),
    )
    op.create_index("ix_picker_nominations_round_id", "picker_nominations", ["round_id"])
    op.create_index("ix_picker_nominations_user_id", "picker_nominations", ["user_id"])
    op.create_index("ix_picker_nominations_movie_id", "picker_nominations", ["movie_id"])


def downgrade() -> None:
    op.drop_index("ix_picker_nominations_movie_id", table_name="picker_nominations")
    op.drop_index("ix_picker_nominations_user_id", table_name="picker_nominations")
    op.drop_index("ix_picker_nominations_round_id", table_name="picker_nominations")
    op.drop_table("picker_nominations")

    op.drop_index("ix_picker_rounds_created_at", table_name="picker_rounds")
    op.drop_index("ix_picker_rounds_completed_at", table_name="picker_rounds")
    op.drop_index("ix_picker_rounds_winner_movie_id", table_name="picker_rounds")
    op.drop_index("ix_picker_rounds_created_by_user_id", table_name="picker_rounds")
    op.drop_index("ix_picker_rounds_status", table_name="picker_rounds")
    op.drop_table("picker_rounds")

    op.drop_table("app_settings")

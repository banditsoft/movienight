"""Add invite display_name, make invite email optional, add users.email_verified_at.

Revision ID: 006_invite_flex
Revises: 005_movie_picker
Create Date: 2026-12-31
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "006_invite_flex"
down_revision: Union[str, None] = "005_movie_picker"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("email_verified_at", sa.DateTime(), nullable=True))

    with op.batch_alter_table("invites") as batch_op:
        batch_op.add_column(
            sa.Column("display_name", sa.String(length=100), nullable=False, server_default="")
        )
        batch_op.alter_column("email", existing_type=sa.String(length=255), nullable=True)


def downgrade() -> None:
    with op.batch_alter_table("invites") as batch_op:
        batch_op.alter_column("email", existing_type=sa.String(length=255), nullable=False)
        batch_op.drop_column("display_name")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("email_verified_at")

"""Make owner foreign keys nullable so deleted users can be replaced with Deleted User.

Revision ID: 007_nullable_owner_fks
Revises: 006_invite_flex
Create Date: 2026-12-31
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "007_nullable_owner_fks"
down_revision: Union[str, None] = "006_invite_flex"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("invites") as batch_op:
        batch_op.alter_column("invited_by_user_id", existing_type=sa.Integer(), nullable=True)

    with op.batch_alter_table("movies") as batch_op:
        batch_op.alter_column("added_by_user_id", existing_type=sa.Integer(), nullable=True)

    with op.batch_alter_table("picker_rounds") as batch_op:
        batch_op.alter_column("created_by_user_id", existing_type=sa.Integer(), nullable=True)


def downgrade() -> None:
    with op.batch_alter_table("picker_rounds") as batch_op:
        batch_op.alter_column("created_by_user_id", existing_type=sa.Integer(), nullable=False)

    with op.batch_alter_table("movies") as batch_op:
        batch_op.alter_column("added_by_user_id", existing_type=sa.Integer(), nullable=False)

    with op.batch_alter_table("invites") as batch_op:
        batch_op.alter_column("invited_by_user_id", existing_type=sa.Integer(), nullable=False)

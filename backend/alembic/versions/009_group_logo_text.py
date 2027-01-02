"""Widen groups.logo_url from VARCHAR(255) to TEXT for uploaded group logos.

Revision ID: 009_group_logo_text
Revises: 008_multi_group
Create Date: 2027-01-02
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "009_group_logo_text"
down_revision: Union[str, None] = "008_multi_group"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("groups") as batch_op:
        batch_op.alter_column(
            "logo_url",
            existing_type=sa.String(length=255),
            type_=sa.Text(),
            existing_nullable=False,
        )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("UPDATE groups SET logo_url = '' WHERE LENGTH(logo_url) > 255"))
    with op.batch_alter_table("groups") as batch_op:
        batch_op.alter_column(
            "logo_url",
            existing_type=sa.Text(),
            type_=sa.String(length=255),
            existing_nullable=False,
        )

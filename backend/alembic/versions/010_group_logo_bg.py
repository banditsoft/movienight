"""Add logo_bg backing option (none, light, dark) to groups table.

Revision ID: 010_group_logo_bg
Revises: 009_group_logo_text
Create Date: 2027-01-02
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "010_group_logo_bg"
down_revision: Union[str, None] = "009_group_logo_text"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "groups",
        sa.Column("logo_bg", sa.String(length=16), nullable=False, server_default="none"),
    )


def downgrade() -> None:
    with op.batch_alter_table("groups") as batch_op:
        batch_op.drop_column("logo_bg")

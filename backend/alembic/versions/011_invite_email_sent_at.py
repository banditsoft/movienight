"""Track when an invite email was last sent on invites.email_sent_at.

Revision ID: 011_invite_email_sent_at
Revises: 010_group_logo_bg
Create Date: 2027-01-02
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "011_invite_email_sent_at"
down_revision: Union[str, None] = "010_group_logo_bg"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("invites", sa.Column("email_sent_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("invites") as batch_op:
        batch_op.drop_column("email_sent_at")

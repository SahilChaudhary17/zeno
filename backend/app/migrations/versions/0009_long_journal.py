"""journal_entries.text holds a long dictated entry

Revision ID: 0009
Revises: 0008
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "journal_entries", "text", existing_type=sa.String(2000), type_=sa.Text(), nullable=False
    )


def downgrade() -> None:
    op.alter_column(
        "journal_entries", "text", existing_type=sa.Text(), type_=sa.String(2000), nullable=False
    )

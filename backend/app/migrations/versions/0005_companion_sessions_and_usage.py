"""companion sessions, long transcripts, Sarvam usage

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-27 15:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "companion_sessions",
        sa.Column("public_id", sa.String(36), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("last_turn_at", sa.DateTime(), nullable=False),
        sa.Column("ended_at", sa.DateTime(), nullable=True),
        sa.Column("end_reason", sa.String(10), nullable=True),
        sa.Column("id", _ID, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_companion_sessions_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_companion_sessions")),
    )
    op.create_index(
        "ix_companion_sessions_user_id_public_id",
        "companion_sessions",
        ["user_id", "public_id"],
    )
    op.add_column("companion_turns", sa.Column("session_id", sa.BigInteger(), nullable=True))
    op.create_index(op.f("ix_companion_turns_session_id"), "companion_turns", ["session_id"])
    op.create_foreign_key(
        op.f("fk_companion_turns_session_id_companion_sessions"),
        "companion_turns",
        "companion_sessions",
        ["session_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.alter_column(
        "companion_turns",
        "transcript",
        existing_type=sa.String(2000),
        type_=sa.Text(),
        existing_nullable=True,
    )
    op.create_table(
        "sarvam_usage",
        sa.Column("id", _ID, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("product", sa.String(10), nullable=False),
        sa.Column("model", sa.String(40), nullable=False),
        sa.Column("operation", sa.String(20), nullable=False),
        sa.Column("units", sa.Integer(), nullable=False),
        sa.Column("unit_type", sa.String(10), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("est_cost_minor", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(3), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_sarvam_usage_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sarvam_usage")),
    )
    op.create_index("ix_sarvam_usage_user_id_created_at", "sarvam_usage", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_table("sarvam_usage")
    op.alter_column(
        "companion_turns",
        "transcript",
        existing_type=sa.Text(),
        type_=sa.String(2000),
        existing_nullable=True,
    )
    op.drop_constraint(
        op.f("fk_companion_turns_session_id_companion_sessions"),
        "companion_turns",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_companion_turns_session_id"), "companion_turns")
    op.drop_column("companion_turns", "session_id")
    op.drop_table("companion_sessions")

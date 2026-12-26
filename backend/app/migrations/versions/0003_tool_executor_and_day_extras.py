"""tool executor, audit, streaks, day extras

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-26 16:50:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ID = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def _owned(table: str) -> list[sa.Column]:  # type: ignore[type-arg]
    return [
        sa.Column("id", _ID, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
    ]


def _fk(table: str, column: str = "user_id", target: str = "users") -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [column],
        [f"{target}.id"],
        name=op.f(f"fk_{table}_{column}_{target}"),
        ondelete="CASCADE",
    )


def upgrade() -> None:
    op.add_column("tasks", sa.Column("estimate_minutes", sa.Integer(), nullable=True))
    op.add_column("tasks", sa.Column("category", sa.String(length=10), nullable=True))

    op.create_table(
        "gratitude",
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("text", sa.String(length=200), nullable=False),
        *_owned("gratitude"),
        _fk("gratitude"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gratitude")),
    )
    op.create_index("ix_gratitude_user_id_date", "gratitude", ["user_id", "date"])

    op.create_table(
        "journal_entries",
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("text", sa.String(length=2000), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        *_owned("journal_entries"),
        _fk("journal_entries"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_journal_entries")),
        sa.UniqueConstraint("user_id", "date", name="uq_journal_entries_user_id_date"),
    )

    op.create_table(
        "day_closes",
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("closed_at", sa.DateTime(), nullable=False),
        *_owned("day_closes"),
        _fk("day_closes"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_day_closes")),
        sa.UniqueConstraint("user_id", "date", name="uq_day_closes_user_id_date"),
    )

    op.create_table(
        "reminders",
        sa.Column("text", sa.String(length=120), nullable=False),
        sa.Column("at", sa.DateTime(), nullable=False),
        sa.Column("fired_at", sa.DateTime(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(), nullable=True),
        *_owned("reminders"),
        _fk("reminders"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reminders")),
    )
    op.create_index("ix_reminders_user_id_at", "reminders", ["user_id", "at"])

    op.create_table(
        "companion_turns",
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("source", sa.String(length=10), nullable=False),
        sa.Column("transcript", sa.String(length=2000), nullable=True),
        sa.Column("intent", sa.String(length=12), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("prompt_version", sa.String(length=20), nullable=True),
        sa.Column("model_output_json", sa.JSON(), nullable=True),
        sa.Column("ref_map_json", sa.JSON(), nullable=True),
        sa.Column("outcome", sa.String(length=15), nullable=False),
        sa.Column("response_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        *_owned("companion_turns"),
        _fk("companion_turns"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_companion_turns")),
        sa.UniqueConstraint("user_id", "request_id", name="uq_companion_turns_request"),
    )

    op.create_table(
        "tool_executions",
        sa.Column("turn_id", sa.BigInteger(), nullable=False),
        sa.Column("batch_id", sa.String(length=36), nullable=False),
        sa.Column("tool", sa.String(length=40), nullable=False),
        sa.Column("tool_version", sa.Integer(), nullable=False),
        sa.Column("args_json", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("summary", sa.String(length=200), nullable=True),
        sa.Column("rejection_code", sa.String(length=40), nullable=True),
        sa.Column("inverse_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        *_owned("tool_executions"),
        _fk("tool_executions"),
        _fk("tool_executions", "turn_id", "companion_turns"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tool_executions")),
    )
    op.create_index("ix_tool_executions_turn_id", "tool_executions", ["turn_id"])
    op.create_index("ix_tool_executions_batch_id", "tool_executions", ["batch_id"])
    op.create_index(
        "ix_tool_executions_user_id_created_at", "tool_executions", ["user_id", "created_at"]
    )

    op.create_table(
        "user_streaks",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("current", sa.Integer(), nullable=False),
        sa.Column("longest", sa.Integer(), nullable=False),
        sa.Column("level", sa.String(length=6), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        _fk("user_streaks"),
        sa.PrimaryKeyConstraint("user_id", name=op.f("pk_user_streaks")),
    )
    op.create_table(
        "daily_activity",
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("kept", sa.Boolean(), nullable=False),
        sa.Column("actions_count", sa.Integer(), nullable=False),
        _fk("daily_activity"),
        sa.PrimaryKeyConstraint("user_id", "date", name=op.f("pk_daily_activity")),
    )


def downgrade() -> None:
    for table in (
        "daily_activity",
        "user_streaks",
        "tool_executions",
        "companion_turns",
        "reminders",
        "day_closes",
        "journal_entries",
        "gratitude",
    ):
        op.drop_table(table)
    op.drop_column("tasks", "category")
    op.drop_column("tasks", "estimate_minutes")

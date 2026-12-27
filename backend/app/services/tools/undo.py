"""Inverse operations: what each execution stores so it can be reverted (AGENTS.md §8.3.3).

An inverse is a list of ops applied in order inside one transaction:
  {"op": "delete", "table", "id", "expect"?}          remove a row the tool created
  {"op": "update", "table", "id", "set", "expect"?}   put columns back; `expect` is the state
                                                       the tool left, so a later change blocks undo
  {"op": "insert", "table", "values"}                  bring back a hard-deleted row
"""

from datetime import date, datetime, time
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import models
from app.services.tools.context import to_json

Op = dict[str, Any]

TABLES: dict[str, type[Any]] = {
    m.__tablename__: m
    for m in (
        models.Block,
        models.Task,
        models.Habit,
        models.HabitLog,
        models.FocusSession,
        models.WaterLog,
        models.StepsEntry,
        models.Book,
        models.ReadingLog,
        models.Expense,
        models.Bill,
        models.Event,
        models.Note,
        models.Day,
        models.Gratitude,
        models.JournalEntry,
        models.DayClose,
        models.Reminder,
        models.WorkoutSet,
        models.SleepLog,
        models.FoodPortion,
        models.Meal,
        models.Jar,
        models.Goal,
        models.Milestone,
        models.ListItem,
        models.Card,
        models.Review,
        models.Person,
        models.Chore,
        models.ChoreLog,
        models.Plant,
        models.Practice,
        models.Pref,
        models.Subject,
        models.Stop,
    )
}


class UndoConflictError(Exception):
    """A row changed after the tool ran, so reverting would clobber the change."""


def delete_op(table: str, row_id: int, expect: dict[str, Any] | None = None) -> Op:
    op: Op = {"op": "delete", "table": table, "id": row_id}
    if expect:
        op["expect"] = {k: to_json(v) for k, v in expect.items()}
    return op


def update_op(
    table: str, row_id: int, values: dict[str, Any], expect: dict[str, Any] | None = None
) -> Op:
    op: Op = {
        "op": "update",
        "table": table,
        "id": row_id,
        "set": {k: to_json(v) for k, v in values.items()},
    }
    if expect:
        op["expect"] = {k: to_json(v) for k, v in expect.items()}
    return op


def insert_op(table: str, values: dict[str, Any]) -> Op:
    return {"op": "insert", "table": table, "values": {k: to_json(v) for k, v in values.items()}}


def _coerce(model: type[Any], column: str, value: Any) -> Any:
    if value is None or not isinstance(value, str):
        return value
    kind = model.__table__.c[column].type.python_type
    if kind is datetime:
        return datetime.fromisoformat(value).replace(microsecond=0)
    if kind is date:
        return date.fromisoformat(value)
    if kind is time:
        return time.fromisoformat(value)
    return value


def _same(left: Any, right: Any) -> bool:
    if isinstance(left, datetime) and isinstance(right, datetime):
        return left.replace(microsecond=0) == right.replace(microsecond=0)
    return bool(left == right)


async def apply_ops(db: AsyncSession, user_id: int, ops: list[Op]) -> None:
    for op in ops:
        model = TABLES[op["table"]]
        if op["op"] == "insert":
            values = {k: _coerce(model, k, v) for k, v in op["values"].items()}
            db.add(model(user_id=user_id, **values))
            continue
        row = await db.scalar(select(model).where(model.id == op["id"], model.user_id == user_id))
        if row is None:
            raise UndoConflictError
        for key, wanted in op.get("expect", {}).items():
            if not _same(getattr(row, key), _coerce(model, key, wanted)):
                raise UndoConflictError
        if op["op"] == "delete":
            await db.delete(row)
        else:
            for key, value in op["set"].items():
                setattr(row, key, _coerce(model, key, value))
    await db.flush()

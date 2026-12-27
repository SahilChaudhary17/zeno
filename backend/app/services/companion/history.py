"""A compact record of the session so far, for the model (AGENTS.md §8.3.3 step 6).

Built from what the backend did, never from model replies about actions. Old handles are
renumbered every turn, so each item is given this turn's handle for the same row.
"""

import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import CompanionTurn, ToolExecution
from app.services.tools import undo
from app.services.tools.refs import PREFIXES, RefMap

MAX_TURNS = 6
MAX_CHARS = 1500


async def turns(db: AsyncSession, session_id: int) -> list[CompanionTurn]:
    """The latest turns of the session, oldest first."""
    rows = await db.scalars(
        select(CompanionTurn)
        .where(CompanionTurn.session_id == session_id)
        .order_by(CompanionTurn.id.desc())
        .limit(MAX_TURNS)
    )
    return list(rows)[::-1]


def _touched(row: ToolExecution, old: dict[str, Any], refs: RefMap) -> list[str]:
    """This turn's handles for the rows an execution was about or created."""
    found: list[str | None] = []
    for name, value in row.args_json.items():
        if name.endswith(("_ref", "_refs")):
            for handle in value if isinstance(value, list) else [value]:
                if isinstance(handle, str) and handle in old:
                    found.append(refs.lookup(handle.rstrip("0123456789"), old[handle]))
    for op in row.inverse_json or []:
        model = undo.TABLES.get(op.get("table", ""))
        if op.get("op") == "delete" and model in PREFIXES:
            found.append(refs.lookup(PREFIXES[model], op["id"]))
    return list(dict.fromkeys(h for h in found if h))


async def build(db: AsyncSession, past: list[CompanionTurn], refs: RefMap) -> list[dict[str, Any]]:
    if not past:
        return []
    executions = list(
        await db.scalars(
            select(ToolExecution)
            .where(
                ToolExecution.turn_id.in_([t.id for t in past]),
                ToolExecution.status.in_(("executed", "undone")),
            )
            .order_by(ToolExecution.id)
        )
    )
    history: list[dict[str, Any]] = []
    for turn in past:
        entry: dict[str, Any] = {"user": (turn.transcript or "")[:300]}
        done = []
        for row in executions:
            if row.turn_id != turn.id:
                continue
            item: dict[str, Any] = {"what": row.summary or row.tool}
            if row.status == "undone":
                item["status"] = "undone"
            elif handles := _touched(row, turn.ref_map_json or {}, refs):
                item["ref"] = handles[0] if len(handles) == 1 else handles
            done.append(item)
        if done:
            entry["done"] = done
        elif turn.outcome == "clarify":
            entry["you_asked"] = turn.response_json.get("reply_text", "")
        if open_question := turn.response_json.get("follow_up"):
            entry["you_asked"] = open_question
        elif turn.outcome == "answer":
            entry["you_answered"] = str(turn.response_json.get("reply_text", ""))[:200]
        history.append(entry)
    while len(history) > 1 and len(json.dumps(history, ensure_ascii=False)) > MAX_CHARS:
        history.pop(0)
    return history

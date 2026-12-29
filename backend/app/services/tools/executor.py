"""Validates, executes, audits and undoes tool calls.

The only code path that writes user content on behalf of the UI or the model.
"""

from collections import Counter
from datetime import UTC, date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.tools import (
    CompanionResponse,
    ExecutedItem,
    Outcome,
    RejectedItem,
    Rejection,
    Source,
    ToolInfo,
    ToolSpec,
    TurnMeta,
)
from app.orm.models import CompanionTurn, ToolExecution, User
from app.services.companion.reply_composer import compose_reply
from app.services.streaks import service as streaks
from app.services.telemetry import service as telemetry
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.registry import TOOLS

Call = tuple[str, dict[str, Any]]
MAX_CALLS = 20
# Entries that are counted twice if a model repeats them while correcting something else.
COUNTED = frozenset({"water.add", "steps.add", "expense.add"})


def entry_key(name: str, args: dict[str, Any]) -> str:
    """What makes two counted entries the same. Currency is optional, so it is left out."""
    kept = {k: v for k, v in args.items() if v is not None and k != "currency"}
    return name + repr(sorted(kept.items()))


def _is_correction(calls: list[Call]) -> bool:
    return any(
        name in ("water.remove", "expense.update") or name.endswith(".delete") for name, _ in calls
    )


class UndoRejectedError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


async def stored_response(
    db: AsyncSession, user_id: int, request_id: str
) -> CompanionResponse | None:
    turn = await db.scalar(
        select(CompanionTurn).where(
            CompanionTurn.user_id == user_id, CompanionTurn.request_id == request_id
        )
    )
    return CompanionResponse.model_validate(turn.response_json) if turn else None


def _reason(error: ValidationError) -> str:
    first = error.errors()[0]
    where = ".".join(str(p) for p in first["loc"] if p != "__root__")
    return f"{where}: {first['msg']}" if where else first["msg"]


def _summary(spec: ToolSpec, values: dict[str, Any]) -> str:
    try:
        return spec.summary_template.format(**values)
    except (KeyError, IndexError):
        return spec.summary_template.split(" {")[0]


async def execute(
    db: AsyncSession,
    user: User,
    *,
    request_id: str,
    calls: list[Call],
    source: Source,
    allowed: frozenset[str] | None = None,
    refs: dict[str, int] | None = None,
    meta: TurnMeta | None = None,
    logged: frozenset[str] = frozenset(),
    follow_up: str | None = None,
) -> CompanionResponse:
    """Run a batch. Rejections are reported per call; any crash rolls the whole batch back."""
    if (stored := await stored_response(db, user.id, request_id)) is not None:
        return stored

    meta = meta or TurnMeta()
    ctx = ToolContext(db=db, user=user, source=source, refs=refs)
    executed: list[tuple[ToolSpec, dict[str, Any], str, list[undo.Op]]] = []
    rejected: list[RejectedItem] = []
    seen: set[str] = set()
    counts: dict[str, int] = {}
    failed = False
    correcting = _is_correction(calls)

    try:
        async with db.begin_nested():
            for index, (name, raw) in enumerate(calls):
                spec = TOOLS.get(name)
                if index >= MAX_CALLS:
                    rejected.append(
                        RejectedItem(
                            tool=name,
                            code="too_many_calls",
                            reason=f"{name} was past {MAX_CALLS} at once, so it was left out",
                        )
                    )
                    continue
                if spec is None:
                    rejected.append(
                        RejectedItem(tool=name, code="unknown_tool", reason="Unknown action")
                    )
                    continue
                if source not in spec.sources or (allowed is not None and name not in allowed):
                    rejected.append(
                        RejectedItem(tool=name, code="tool_not_allowed", reason="Not allowed here")
                    )
                    continue
                try:
                    args = spec.args_model.model_validate(raw)
                except ValidationError as error:
                    rejected.append(
                        RejectedItem(tool=name, code="invalid_args", reason=_reason(error))
                    )
                    continue
                key = name + repr(sorted(args.model_dump(mode="json").items(), key=str))
                if key in seen:
                    rejected.append(RejectedItem(tool=name, code="duplicate", reason="Duplicate"))
                    continue
                seen.add(key)
                if (
                    correcting
                    and name in COUNTED
                    and entry_key(name, args.model_dump(mode="json")) in logged
                ):
                    if name == "expense.add":
                        again = f"the {args.model_dump()['label']} expense"
                    elif name == "water.add":
                        again = f"{args.model_dump()['glasses']} glass(es) of water"
                    else:
                        again = f"{args.model_dump()['count']} steps"
                    rejected.append(
                        RejectedItem(
                            tool=name,
                            code="duplicate",
                            reason=f"{again} was already logged in this chat, so not added again",
                        )
                    )
                    continue
                counts[name] = counts.get(name, 0) + 1
                if counts[name] > spec.max_per_turn:
                    rejected.append(
                        RejectedItem(tool=name, code="too_many_calls", reason="Too many at once")
                    )
                    continue
                try:
                    async with db.begin_nested():
                        result = await spec.handler(ctx, args)
                except Rejection as rule:
                    rejected.append(RejectedItem(tool=name, code=rule.code, reason=rule.reason))
                    continue
                executed.append(
                    (
                        spec,
                        args.model_dump(mode="json"),
                        _summary(spec, result.summary),
                        result.inverse,
                    )
                )
    except Exception:
        failed = True
        executed.clear()

    batch_id = request_id
    items: list[ExecutedItem] = []
    if failed:
        reply = "Something went wrong. Nothing was changed."
        outcome = "failed"
    else:
        reply = compose_reply(
            [ExecutedItem(execution_id="", tool=s.name, summary=m) for s, _, m, _ in executed],
            rejected,
        )
        outcome = "executed" if executed else "failed"

    turn = CompanionTurn(
        user_id=user.id,
        request_id=request_id,
        source=source,
        outcome=outcome,
        response_json={},
        **meta.columns(),
    )
    db.add(turn)
    await db.flush()
    for spec, args_json, message, inverse in executed:
        row = ToolExecution(
            user_id=user.id,
            turn_id=turn.id,
            batch_id=batch_id,
            tool=spec.name,
            tool_version=spec.version,
            args_json=args_json,
            source=source,
            status="executed",
            summary=message[:200],
            inverse_json=inverse,
        )
        db.add(row)
        await db.flush()
        items.append(ExecutedItem(execution_id=str(row.id), tool=spec.name, summary=message))
    for item in rejected:
        db.add(
            ToolExecution(
                user_id=user.id,
                turn_id=turn.id,
                batch_id=batch_id,
                tool=item.tool[:40],
                tool_version=TOOLS[item.tool].version if item.tool in TOOLS else 0,
                args_json={},
                source=source,
                status="rejected",
                rejection_code=item.code[:40],
                summary=item.reason[:200],
            )
        )

    if failed:
        follow_up = None
    response = CompanionResponse(
        request_id=request_id,
        outcome=outcome,
        transcript=meta.transcript,
        intent=meta.intent_out(),
        reply_text=f"{reply} {follow_up}" if follow_up else reply,
        follow_up=follow_up,
        executed=items,
        rejected=rejected,
        batch_id=batch_id if items else None,
    )
    turn.response_json = response.model_dump(mode="json")
    if items:
        await streaks.record_activity(db, user.id, ctx.today, len(items))
    try:
        await db.commit()
    except IntegrityError:  # the same request_id raced us: return the winner's response
        await db.rollback()
        if (stored := await stored_response(db, user.id, request_id)) is not None:
            return stored
        raise
    if items:
        await telemetry.emit(
            db,
            user,
            "tools_executed",
            {"tools": [i.tool for i in items], "source": source, "count": len(items)},
        )
    return response


async def record_reply(
    db: AsyncSession,
    user: User,
    *,
    request_id: str,
    outcome: Outcome,
    reply_text: str,
    meta: TurnMeta,
    flow: str | None = None,
    executed: list[ExecutedItem] | None = None,
    rejected: list[RejectedItem] | None = None,
    batch_id: str | None = None,
    follow_up: str | None = None,
) -> CompanionResponse:
    """Store a turn under its own words: one that changed nothing, or a step of a flow
    reporting what the executor did for it."""
    response = CompanionResponse(
        request_id=request_id,
        outcome=outcome,
        transcript=meta.transcript,
        intent=meta.intent_out(),
        reply_text=reply_text,
        flow=flow,
        executed=executed or [],
        rejected=rejected or [],
        batch_id=batch_id,
        follow_up=follow_up,
    )
    db.add(
        CompanionTurn(
            user_id=user.id,
            request_id=request_id,
            source="llm",
            outcome=outcome,
            response_json=response.model_dump(mode="json"),
            **meta.columns(),
        )
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        if (stored := await stored_response(db, user.id, request_id)) is not None:
            return stored
        raise
    return response


async def undo_executions(
    db: AsyncSession,
    user: User,
    *,
    request_id: str,
    batch_id: str | None = None,
    execution_ids: list[str] | None = None,
    meta: TurnMeta | None = None,
) -> CompanionResponse:
    """Revert a whole batch or single items. Blocked if the rows changed since."""
    if (stored := await stored_response(db, user.id, request_id)) is not None:
        return stored
    query = select(ToolExecution).where(
        ToolExecution.user_id == user.id, ToolExecution.status == "executed"
    )
    if batch_id:
        query = query.where(ToolExecution.batch_id == batch_id)
    elif execution_ids:
        query = query.where(ToolExecution.id.in_([int(i) for i in execution_ids if i.isdigit()]))
    else:
        raise UndoRejectedError("Nothing to undo.")
    rows = list((await db.scalars(query.order_by(ToolExecution.id.desc()))).all())
    if not rows:
        raise UndoRejectedError("Nothing to undo.")

    try:
        async with db.begin_nested():
            for row in rows:  # newest first, so later changes unwind before earlier ones
                await undo.apply_ops(db, user.id, row.inverse_json or [])
                row.status = "undone"
            zone = ZoneInfo(user.timezone)
            taken = Counter(r.created_at.replace(tzinfo=UTC).astimezone(zone).date() for r in rows)
            await streaks.remove_activity(db, user.id, taken, datetime.now(zone).date())
    except undo.UndoRuleError as error:
        raise UndoRejectedError(str(error)) from error
    except (undo.UndoConflictError, IntegrityError) as error:  # or the row was made again
        raise UndoRejectedError("Can't undo; that item changed since.") from error

    summaries = ["Undid: " + "; ".join(r.summary or r.tool for r in reversed(rows)) + "."]
    turn = CompanionTurn(
        user_id=user.id,
        request_id=request_id,
        source="llm" if meta else "ui",  # "llm": said to the companion
        outcome="executed",
        response_json={},
        **(meta.columns() if meta else {}),
    )
    response = CompanionResponse(
        request_id=request_id,
        outcome="executed",
        transcript=meta.transcript if meta else None,
        reply_text=summaries[0],
    )
    turn.response_json = response.model_dump(mode="json")
    db.add(turn)
    await db.commit()
    scope = "batch" if batch_id else "item"
    await telemetry.emit(db, user, "undo_used", {"count": len(rows), "scope": scope})
    return response


def tool_infos() -> list[ToolInfo]:
    return [
        ToolInfo(
            name=s.name,
            version=s.version,
            description=s.description,
            tier=s.tier,
            args_schema=s.args_model.model_json_schema(),
        )
        for s in TOOLS.values()
    ]


async def activity(db: AsyncSession, user: User, limit: int = 50) -> list[ToolExecution]:
    query = (
        select(ToolExecution)
        .where(ToolExecution.user_id == user.id, ToolExecution.status.in_(("executed", "undone")))
        .order_by(ToolExecution.id.desc())
        .limit(limit)
    )
    return list((await db.scalars(query)).all())


__all__ = ["date", "execute", "tool_infos", "undo_executions"]

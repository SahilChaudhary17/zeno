"""The focus timer's tools. Its state and its end live in `app.services.day.focus_timer`."""

from dataclasses import replace
from datetime import timedelta
from typing import Annotated, Any

from pydantic import Field, model_validator

from app.custom_types.tools import HandlerResult, Rejection, ToolArgs
from app.orm.models import FocusSession, Pref
from app.services.day import focus_timer as timers
from app.services.day.focus_timer import MAX_MINUTES, MIN_LOGGED, Timer
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, update

DEFAULT_MINUTES = 25
NO_TIMER = Rejection("rule_violation:no_timer", "There's no focus timer running")

Minutes = Annotated[int, Field(ge=1, le=MAX_MINUTES)]


class FocusStartArgs(ToolArgs):
    minutes: Annotated[Minutes, Field(description="Length in minutes. 25 if none was said.")] = (
        DEFAULT_MINUTES
    )


class FocusUpdateArgs(ToolArgs):
    minutes: Annotated[Minutes | None, Field(description="The new whole length.")] = None
    add_minutes: Annotated[
        int | None, Field(ge=-MAX_MINUTES, le=MAX_MINUTES, description="Below 0 takes time off.")
    ] = None

    @model_validator(mode="after")
    def _one(self) -> "FocusUpdateArgs":
        if (self.minutes is None) == (self.add_minutes is None) or self.add_minutes == 0:
            raise ValueError("give either minutes or add_minutes")
        return self


class FocusStopArgs(ToolArgs):
    save: Annotated[
        bool, Field(description="Log the minutes focused so far. False throws them away.")
    ] = True


class NoArgs(ToolArgs):
    pass


def _left(timer: Timer, ctx: ToolContext) -> int:
    """Whole minutes to go, rounded up, as people say it."""
    return -(-timer.left_at(ctx.now) // 60)


async def _active(ctx: ToolContext) -> tuple[Pref, Timer]:
    await timers.settle(ctx.db, ctx.user, ctx.now)  # one that has just run out is over
    row = await timers.pref_row(ctx.db, ctx.uid)
    timer = timers.read(row.value_json) if row else None
    if row is None or timer is None:
        raise NO_TIMER
    return row, timer


async def _save(ctx: ToolContext, value: dict[str, Any], summary: dict[str, Any]) -> HandlerResult:
    row = await timers.pref_row(ctx.db, ctx.uid)
    if row is None:
        pref = Pref(user_id=ctx.uid, key=timers.KEY, value_json=value)
        return await create(ctx, pref, "prefs", summary, reused=True)
    return await update(ctx, row, "prefs", summary, value_json=value)


async def focus_start(ctx: ToolContext, args: FocusStartArgs) -> HandlerResult:
    """A new timer. One already going is replaced; undo brings it back."""
    await timers.settle(ctx.db, ctx.user, ctx.now)
    timer = timers.started(ctx.today, args.minutes, ctx.now)
    return await _save(ctx, timer.as_json(), {"minutes": args.minutes})


async def focus_pause(ctx: ToolContext, args: NoArgs) -> HandlerResult:
    row, timer = await _active(ctx)
    if not timer.running:
        raise Rejection("no_change", "The focus timer is already paused")
    paused = replace(timer, ends_at=None, left=timer.left_at(ctx.now))
    return await update(
        ctx, row, "prefs", {"left": _left(paused, ctx)}, value_json=paused.as_json()
    )


async def focus_resume(ctx: ToolContext, args: NoArgs) -> HandlerResult:
    row, timer = await _active(ctx)
    if timer.running:
        raise Rejection("no_change", "The focus timer is already running")
    going = replace(timer, ends_at=ctx.now + timedelta(seconds=timer.left_at(ctx.now)), left=None)
    return await update(ctx, row, "prefs", {"left": _left(going, ctx)}, value_json=going.as_json())


async def focus_update(ctx: ToolContext, args: FocusUpdateArgs) -> HandlerResult:
    """A new length, keeping the time already focused."""
    row, timer = await _active(ctx)
    minutes = args.minutes if args.minutes is not None else timer.minutes + (args.add_minutes or 0)
    if not 1 <= minutes <= MAX_MINUTES:
        raise Rejection("rule_violation:length", f"A focus timer runs 1 to {MAX_MINUTES} minutes")
    if minutes == timer.minutes:
        raise Rejection("no_change", f"The focus timer is already {minutes} min")
    elapsed = timer.elapsed_at(ctx.now)
    if minutes * 60 <= elapsed:
        done = elapsed // 60
        raise Rejection(
            "rule_violation:too_short",
            f"{done} min have already gone by. Stop the timer to finish now.",
        )
    left = minutes * 60 - elapsed
    changed = replace(
        timer,
        minutes=minutes,
        ends_at=ctx.now + timedelta(seconds=left) if timer.running else None,
        left=None if timer.running else left,
    )
    summary = {"minutes": minutes, "left": _left(changed, ctx)}
    return await update(ctx, row, "prefs", summary, value_json=changed.as_json())


async def focus_stop(ctx: ToolContext, args: FocusStopArgs) -> HandlerResult:
    """Ends the timer early. With `save`, the minutes focused so far go to its day."""
    row, timer = await _active(ctx)
    focused = timer.elapsed_at(ctx.now) // 60
    logged = args.save and focused >= MIN_LOGGED
    note = f" · {focused} min saved" if logged else ""
    result = await update(ctx, row, "prefs", {"note": note}, value_json={})
    if logged:
        total = await timers.focused_on(ctx.db, ctx.uid, timer.date)
        if total + focused > timers.DAILY_CAP:
            raise Rejection("rule_violation:daily_cap", "That's more focus time than a day holds")
        session = FocusSession(user_id=ctx.uid, date=timer.date, minutes=focused)
        ctx.db.add(session)
        await ctx.db.flush()
        result.inverse.append(undo.delete_op("focus_sessions", session.id))
    return result

from datetime import date as Date
from typing import Annotated

from pydantic import Field
from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Habit, HabitLog
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create

MAX_HABITS = 12


class HabitCreateArgs(ToolArgs):
    name: text(40)  # type: ignore[valid-type]
    target_per_week: Annotated[int, Field(ge=1, le=7)]


class HabitLogArgs(ToolArgs):
    habit_ref: Ref
    date: Date


async def habit_create(ctx: ToolContext, args: HabitCreateArgs) -> HandlerResult:
    active = await ctx.db.scalar(
        select(func.count()).where(Habit.user_id == ctx.uid, Habit.archived_at.is_(None))
    )
    if (active or 0) >= MAX_HABITS:
        raise Rejection("rule_violation:habit_limit", f"You can keep up to {MAX_HABITS} habits")
    row = Habit(user_id=ctx.uid, name=args.name, target_per_week=args.target_per_week)
    return await create(ctx, row, "habits", {"name": args.name})


async def _log_for(ctx: ToolContext, habit_id: int, day: Date) -> HabitLog | None:
    return await ctx.db.scalar(
        select(HabitLog).where(
            HabitLog.user_id == ctx.uid, HabitLog.habit_id == habit_id, HabitLog.date == day
        )
    )


async def _habit(ctx: ToolContext, ref: Ref) -> Habit:
    habit = await ctx.owned(Habit, ref, soft_delete=False)
    if habit.archived_at is not None:
        raise Rejection("unknown_ref", "That habit doesn't exist")
    return habit


async def habit_log(ctx: ToolContext, args: HabitLogArgs) -> HandlerResult:
    habit = await _habit(ctx, args.habit_ref)
    ctx.check_date(args.date)
    if await _log_for(ctx, habit.id, args.date):
        raise Rejection("rule_violation:already_logged", "Already logged for that day")
    row = HabitLog(user_id=ctx.uid, habit_id=habit.id, date=args.date)
    return await create(ctx, row, "habit_logs", {"name": habit.name})


async def habit_unlog(ctx: ToolContext, args: HabitLogArgs) -> HandlerResult:
    habit = await _habit(ctx, args.habit_ref)
    ctx.check_date(args.date)
    row = await _log_for(ctx, habit.id, args.date)
    if row is None:
        raise Rejection("rule_violation:not_logged", "Nothing logged for that day")
    await ctx.db.delete(row)
    await ctx.db.flush()
    inverse = [undo.insert_op("habit_logs", {"habit_id": habit.id, "date": args.date})]
    return HandlerResult({"name": habit.name}, inverse)

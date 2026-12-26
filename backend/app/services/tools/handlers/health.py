from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field
from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Rejection, ToolArgs
from app.orm.models import Day, FocusSession, StepsEntry, WaterLog
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create

WATER_DAILY_CAP = 30
FOCUS_DAILY_CAP = 960


class WaterAddArgs(ToolArgs):
    glasses: Annotated[int, Field(ge=1, le=10)]


class StepsSetArgs(ToolArgs):
    count: Annotated[int, Field(ge=0, le=100_000)]
    date: Date


class FocusLogArgs(ToolArgs):
    minutes: Annotated[int, Field(ge=5, le=240)]
    date: Date


class MoodSetArgs(ToolArgs):
    value: Literal["rough", "low", "okay", "good"]
    date: Date


async def water_add(ctx: ToolContext, args: WaterAddArgs) -> HandlerResult:
    today = ctx.today
    total = await ctx.db.scalar(
        select(func.coalesce(func.sum(WaterLog.glasses), 0)).where(
            WaterLog.user_id == ctx.uid, WaterLog.date == today
        )
    )
    if int(total or 0) + args.glasses > WATER_DAILY_CAP:
        raise Rejection("rule_violation:daily_cap", f"Water is capped at {WATER_DAILY_CAP} a day")
    row = WaterLog(user_id=ctx.uid, date=today, glasses=args.glasses)
    return await create(ctx, row, "water_logs", {"glasses": args.glasses})


async def steps_set(ctx: ToolContext, args: StepsSetArgs) -> HandlerResult:
    ctx.check_date(args.date)
    row = await ctx.db.scalar(
        select(StepsEntry).where(StepsEntry.user_id == ctx.uid, StepsEntry.date == args.date)
    )
    summary = {"count": args.count}
    if row is None:
        row = StepsEntry(user_id=ctx.uid, date=args.date, count=args.count)
        return await create(ctx, row, "steps_entries", summary)
    before = row.count
    row.count = args.count
    await ctx.db.flush()
    inverse = [undo.update_op("steps_entries", row.id, {"count": before}, {"count": args.count})]
    return HandlerResult(summary, inverse)


async def focus_log(ctx: ToolContext, args: FocusLogArgs) -> HandlerResult:
    ctx.check_date(args.date)
    total = await ctx.db.scalar(
        select(func.coalesce(func.sum(FocusSession.minutes), 0)).where(
            FocusSession.user_id == ctx.uid, FocusSession.date == args.date
        )
    )
    if int(total or 0) + args.minutes > FOCUS_DAILY_CAP:
        raise Rejection("rule_violation:daily_cap", "That's more focus time than a day holds")
    row = FocusSession(user_id=ctx.uid, date=args.date, minutes=args.minutes)
    return await create(ctx, row, "focus_sessions", {"minutes": args.minutes})


async def mood_set(ctx: ToolContext, args: MoodSetArgs) -> HandlerResult:
    ctx.check_date(args.date)
    row = await ctx.db.scalar(select(Day).where(Day.user_id == ctx.uid, Day.date == args.date))
    if row is None:
        row = Day(user_id=ctx.uid, date=args.date, mood=args.value)
        return await create(ctx, row, "days", {})
    before = row.mood
    row.mood = args.value
    await ctx.db.flush()
    inverse = [undo.update_op("days", row.id, {"mood": before}, {"mood": args.value})]
    return HandlerResult({}, inverse)

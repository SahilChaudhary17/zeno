from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field
from sqlalchemy import func, select

from app.custom_types.tools import MAX_COUNT, HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import (
    Day,
    FocusSession,
    FoodPortion,
    ListItem,
    Meal,
    SleepLog,
    StepsEntry,
    WaterLog,
    WorkoutSet,
)
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import LocalTime, create, soft_delete, update

FOCUS_DAILY_CAP = 960


class WaterAddArgs(ToolArgs):
    glasses: Annotated[int, Field(ge=1, le=MAX_COUNT)]


class StepsSetArgs(ToolArgs):
    count: Annotated[int, Field(ge=0, le=MAX_COUNT)]
    date: Date


class FocusLogArgs(ToolArgs):
    minutes: Annotated[int, Field(ge=5, le=240)]
    date: Date


class MoodSetArgs(ToolArgs):
    value: Literal["rough", "low", "okay", "good"]
    date: Date


class MoodDateArgs(ToolArgs):
    date: Date


async def water_add(ctx: ToolContext, args: WaterAddArgs) -> HandlerResult:
    today = ctx.today
    row = WaterLog(user_id=ctx.uid, date=today, glasses=args.glasses)
    return await create(ctx, row, "water_logs", {"glasses": args.glasses})


async def water_remove(ctx: ToolContext, args: WaterAddArgs) -> HandlerResult:
    """Takes glasses back from today, newest entries first."""
    rows = list(
        await ctx.db.scalars(
            select(WaterLog)
            .where(WaterLog.user_id == ctx.uid, WaterLog.date == ctx.today, WaterLog.glasses > 0)
            .order_by(WaterLog.id.desc())
        )
    )
    if sum(row.glasses for row in rows) < args.glasses:
        raise Rejection("rule_violation:nothing_to_remove", "Not that much water is logged today")
    left, inverse = args.glasses, []
    for row in rows:
        if not left:
            break
        taken = min(left, row.glasses)
        left -= taken
        changed = await update(ctx, row, "water_logs", {}, glasses=row.glasses - taken)
        inverse += changed.inverse
    return HandlerResult({"glasses": args.glasses}, inverse)


async def steps_set(ctx: ToolContext, args: StepsSetArgs) -> HandlerResult:
    ctx.check_date(args.date)
    row = await ctx.db.scalar(
        select(StepsEntry).where(StepsEntry.user_id == ctx.uid, StepsEntry.date == args.date)
    )
    summary = {"count": args.count}
    if row is None:
        row = StepsEntry(user_id=ctx.uid, date=args.date, count=args.count)
        return await create(ctx, row, "steps_entries", summary, reused=True)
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


def _mood_day(ctx: ToolContext, day: Date) -> Date:
    ctx.check_date(day)
    if day > ctx.today:
        raise Rejection("rule_violation:future_date", "A day to come has no mood yet")
    return day


async def mood_set(ctx: ToolContext, args: MoodSetArgs) -> HandlerResult:
    _mood_day(ctx, args.date)
    summary = {"value": args.value}
    row = await ctx.db.scalar(select(Day).where(Day.user_id == ctx.uid, Day.date == args.date))
    if row is None:
        row = Day(user_id=ctx.uid, date=args.date, mood=args.value)
        return await create(ctx, row, "days", summary, reused=True)
    if row.mood == args.value:
        raise Rejection("no_change", f"That day is already marked {args.value}")
    return await update(ctx, row, "days", summary, mood=args.value)


async def mood_clear(ctx: ToolContext, args: MoodDateArgs) -> HandlerResult:
    """Tier 2: the day keeps its row, without a mood; undo puts the mood back."""
    _mood_day(ctx, args.date)
    row = await ctx.db.scalar(select(Day).where(Day.user_id == ctx.uid, Day.date == args.date))
    if row is None or row.mood is None:
        raise Rejection("rule_violation:not_set", "No mood is set for that day")
    summary = {"date": args.date.isoformat(), "value": row.mood}
    return await update(ctx, row, "days", summary, mood=None)


Muscle = Literal["legs", "core", "back", "chest", "arms", "shoulders", "full"]
FoodGroup = Literal["vegetables", "fruit", "grains", "protein", "dairy"]


class StepsAddArgs(ToolArgs):
    count: Annotated[int, Field(ge=1, le=MAX_COUNT)]


class SleepLogArgs(ToolArgs):
    date: Date
    bed: LocalTime
    wake: LocalTime


class FoodAddArgs(ToolArgs):
    group: FoodGroup
    date: Date


class WorkoutAddArgs(ToolArgs):
    exercise: text(60)  # type: ignore[valid-type]
    muscle: Muscle
    sets: Annotated[int, Field(ge=1, le=100)]
    reps: Annotated[int, Field(ge=1, le=MAX_COUNT)]
    date: Date


class SetDoneArgs(ToolArgs):
    set_ref: Ref
    done: bool


class SetRefArgs(ToolArgs):
    set_ref: Ref


class MealPlanArgs(ToolArgs):
    date: Date
    title: text(80)  # type: ignore[valid-type]
    ingredients: Annotated[list[text(60)], Field(max_length=12)] = []  # type: ignore[valid-type]


class MealRefArgs(ToolArgs):
    meal_ref: Ref


async def steps_add(ctx: ToolContext, args: StepsAddArgs) -> HandlerResult:
    row = await ctx.db.scalar(
        select(StepsEntry).where(StepsEntry.user_id == ctx.uid, StepsEntry.date == ctx.today)
    )
    total = (row.count if row else 0) + args.count
    if total > MAX_COUNT:
        raise Rejection("rule_violation:too_much", "That number is too large to store")
    summary = {"count": args.count, "total": total}
    if row is None:
        row = StepsEntry(user_id=ctx.uid, date=ctx.today, count=total)
        return await create(ctx, row, "steps_entries", summary, reused=True)
    return await update(ctx, row, "steps_entries", summary, count=total)


async def sleep_log(ctx: ToolContext, args: SleepLogArgs) -> HandlerResult:
    ctx.check_date(args.date)
    if args.bed == args.wake:
        raise Rejection("rule_violation:bad_range", "Bed and wake time can't be the same")
    row = await ctx.db.scalar(
        select(SleepLog).where(SleepLog.user_id == ctx.uid, SleepLog.date == args.date)
    )
    minutes = (args.wake.hour - args.bed.hour) * 60 + args.wake.minute - args.bed.minute
    minutes %= 24 * 60
    summary = {"hours": f"{minutes // 60}h {minutes % 60:02d}m"}
    if row is None:
        row = SleepLog(user_id=ctx.uid, date=args.date, bed=args.bed, wake=args.wake)
        return await create(ctx, row, "sleep_logs", summary, reused=True)
    return await update(ctx, row, "sleep_logs", summary, bed=args.bed, wake=args.wake)


async def food_add(ctx: ToolContext, args: FoodAddArgs) -> HandlerResult:
    ctx.check_date(args.date)
    count = await ctx.db.scalar(
        select(func.count()).where(
            FoodPortion.user_id == ctx.uid,
            FoodPortion.date == args.date,
            FoodPortion.food_group == args.group,
        )
    )
    if (count or 0) >= 12:
        raise Rejection("rule_violation:daily_cap", "That group is already full for the day")
    row = FoodPortion(user_id=ctx.uid, date=args.date, food_group=args.group)
    return await create(ctx, row, "food_portions", {"group": args.group})


async def workout_add(ctx: ToolContext, args: WorkoutAddArgs) -> HandlerResult:
    ctx.check_date(args.date)
    inverse = []
    for _ in range(args.sets):
        row = WorkoutSet(
            user_id=ctx.uid,
            date=args.date,
            exercise=args.exercise,
            muscle=args.muscle,
            reps=args.reps,
        )
        made = await create(ctx, row, "workout_sets", {})
        inverse += made.inverse
    summary = {"sets": args.sets, "reps": args.reps, "exercise": args.exercise}
    return HandlerResult(summary, inverse)


async def workout_set_done(ctx: ToolContext, args: SetDoneArgs) -> HandlerResult:
    row = await ctx.owned(WorkoutSet, args.set_ref)
    if row.done == args.done:
        raise Rejection("rule_violation:no_change", "That set is already like that")
    summary = {"exercise": row.exercise, "state": "done" if args.done else "open"}
    return await update(ctx, row, "workout_sets", summary, done=args.done)


async def workout_delete(ctx: ToolContext, args: SetRefArgs) -> HandlerResult:
    row = await ctx.owned(WorkoutSet, args.set_ref)
    return await soft_delete(ctx, row, "workout_sets", {"exercise": row.exercise})


async def meal_plan(ctx: ToolContext, args: MealPlanArgs) -> HandlerResult:
    """A planned meal also puts its ingredients on the grocery list."""
    ctx.check_date(args.date)
    meal = Meal(user_id=ctx.uid, date=args.date, title=args.title)
    made = await create(ctx, meal, "meals", {"title": args.title})
    for ingredient in args.ingredients:
        item = ListItem(user_id=ctx.uid, list_name="groceries", text=ingredient, meal_id=meal.id)
        made.inverse += (await create(ctx, item, "list_items", {})).inverse
    return made


async def meal_delete(ctx: ToolContext, args: MealRefArgs) -> HandlerResult:
    meal = await ctx.owned(Meal, args.meal_ref)
    made = await soft_delete(ctx, meal, "meals", {"title": meal.title})
    items = await ctx.db.scalars(
        select(ListItem).where(
            ListItem.user_id == ctx.uid,
            ListItem.meal_id == meal.id,
            ListItem.done.is_(False),
            ListItem.deleted_at.is_(None),
        )
    )
    for item in list(items):
        made.inverse += (await soft_delete(ctx, item, "list_items", {})).inverse
    return made

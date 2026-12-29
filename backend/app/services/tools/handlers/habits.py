from datetime import date as Date
from typing import Annotated

from pydantic import Field, model_validator
from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Habit, HabitLog
from app.services.day.weekdays import Weekday, from_mask, to_mask
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, update

MAX_HABITS = 12
PerWeek = Annotated[int, Field(ge=1, le=7)]
Weekdays = Annotated[
    list[Weekday],
    Field(max_length=7, description="The weekdays it is for. Empty: any days of the week."),
]


def _unique(days: list[Weekday] | None) -> None:
    if days and len(set(days)) != len(days):
        raise ValueError("a weekday is listed twice")


class HabitCreateArgs(ToolArgs):
    name: text(40)  # type: ignore[valid-type]
    target_per_week: PerWeek | None = None
    weekdays: Weekdays | None = None

    @model_validator(mode="after")
    def _how_often(self) -> "HabitCreateArgs":
        _unique(self.weekdays)
        if self.target_per_week is None and not self.weekdays:
            raise ValueError("give target_per_week or weekdays")
        return self


class HabitUpdateArgs(ToolArgs):
    habit_ref: Ref
    name: text(40) | None = None  # type: ignore[valid-type]
    target_per_week: PerWeek | None = None
    weekdays: Weekdays | None = None  # [] clears the days: any days again

    @model_validator(mode="after")
    def _something(self) -> "HabitUpdateArgs":
        _unique(self.weekdays)
        if self.name is None and self.target_per_week is None and self.weekdays is None:
            raise ValueError("give at least one field to change")
        return self


def _mismatch(target: int) -> Rejection:
    return Rejection(
        "rule_violation:weekdays_mismatch",
        f"Pick {target} weekday{'s' if target > 1 else ''}, or leave the days open",
    )


def _schedule(target: int | None, days: list[Weekday]) -> tuple[int, int | None]:
    """The target and weekday mask for a set of days. The days decide the target."""
    if target is not None and target != len(days):
        raise _mismatch(target)
    return len(days), to_mask(days)


class HabitRefArgs(ToolArgs):
    habit_ref: Ref


class HabitLogArgs(ToolArgs):
    habit_ref: Ref
    date: Date


async def _name_taken(ctx: ToolContext, name: str, ignore: int | None = None) -> bool:
    """Two active habits with one name would leave "ticked my run" with two meanings."""
    query = select(Habit.id).where(
        Habit.user_id == ctx.uid,
        Habit.archived_at.is_(None),
        func.lower(Habit.name) == name.lower(),
    )
    if ignore is not None:
        query = query.where(Habit.id != ignore)
    return await ctx.db.scalar(query.limit(1)) is not None


def _taken(name: str) -> Rejection:
    return Rejection("rule_violation:duplicate_name", f"You already have a habit called {name}")


async def habit_create(ctx: ToolContext, args: HabitCreateArgs) -> HandlerResult:
    active = await ctx.db.scalar(
        select(func.count()).where(Habit.user_id == ctx.uid, Habit.archived_at.is_(None))
    )
    if (active or 0) >= MAX_HABITS:
        raise Rejection("rule_violation:habit_limit", f"You can keep up to {MAX_HABITS} habits")
    if await _name_taken(ctx, args.name):
        raise _taken(args.name)
    if args.weekdays:
        target, mask = _schedule(args.target_per_week, args.weekdays)
    else:
        target, mask = args.target_per_week or 7, None  # the validator ensured a target
    row = Habit(user_id=ctx.uid, name=args.name, target_per_week=target, weekdays_mask=mask)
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


async def habit_update(ctx: ToolContext, args: HabitUpdateArgs) -> HandlerResult:
    habit = await _habit(ctx, args.habit_ref)
    changes: dict[str, str | int | None] = {}
    name = args.name
    if name is not None and name != habit.name:
        # A new capitalisation of its own name ("run" -> "Run") is not a clash.
        if await _name_taken(ctx, name, ignore=habit.id):
            raise _taken(name)
        changes["name"] = name
    target, mask = habit.target_per_week, habit.weekdays_mask
    if args.weekdays:
        target, mask = _schedule(args.target_per_week, args.weekdays)
    elif args.weekdays is not None:  # [] : any days again
        target, mask = args.target_per_week or target, None
    elif args.target_per_week is not None:
        target = args.target_per_week
        if target == 7:
            mask = None  # every day needs no schedule
        elif mask is not None and target != len(from_mask(mask)):
            raise _mismatch(target)
    if target != habit.target_per_week:
        changes["target_per_week"] = target
    if mask != habit.weekdays_mask:
        changes["weekdays_mask"] = mask
    if not changes:
        raise Rejection("no_change", "That habit already looks like that")
    return await update(ctx, habit, "habits", {"name": name or habit.name}, **changes)


async def habit_archive(ctx: ToolContext, args: HabitRefArgs) -> HandlerResult:
    """Tier 2: the habit leaves the day and frees a slot; its ticks are kept for undo."""
    habit = await _habit(ctx, args.habit_ref)
    return await update(ctx, habit, "habits", {"name": habit.name}, archived_at=ctx.now)


async def habit_log(ctx: ToolContext, args: HabitLogArgs) -> HandlerResult:
    habit = await _habit(ctx, args.habit_ref)
    ctx.check_date(args.date)
    if args.date > ctx.today:
        raise Rejection("rule_violation:future_date", "You can't tick a habit for a day to come")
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

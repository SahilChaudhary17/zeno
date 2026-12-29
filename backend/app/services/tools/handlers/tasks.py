from collections.abc import Iterable
from datetime import date as Date
from typing import Annotated, Any, Literal

from pydantic import Field, model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Task
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

Category = Literal["work", "money", "health", "life", "home"]
Minutes = Annotated[int, Field(ge=5, le=480)]
TOP_THREE = 3
NO_MINUTES = 0  # task.update: remove the estimate
NO_CATEGORY = "none"  # task.update: remove the category


class TaskCreateArgs(ToolArgs):
    title: text(120)  # type: ignore[valid-type]
    date: Date | None = None
    top_three: bool = False
    minutes: Minutes | None = None
    category: Category | None = None


class TaskUpdateArgs(ToolArgs):
    task_ref: Ref
    title: text(120) | None = None  # type: ignore[valid-type]
    date: Date | None = None
    top_three: bool | None = None
    minutes: Annotated[
        Minutes | Literal[0] | None, Field(description="Minutes, 5 to 480. 0 removes the estimate.")
    ] = None
    category: Annotated[
        Category | Literal["none"] | None, Field(description='"none" removes the category.')
    ] = None

    @model_validator(mode="after")
    def _something(self) -> "TaskUpdateArgs":
        fields = (self.title, self.date, self.top_three, self.minutes, self.category)
        if all(f is None for f in fields):
            raise ValueError("give at least one field to change")
        return self


class TaskRefArgs(ToolArgs):
    task_ref: Ref


class SetTopThreeArgs(ToolArgs):
    task_refs: Annotated[list[Ref], Field(min_length=1, max_length=TOP_THREE)]
    date: Date


async def _top_count(db: AsyncSession, uid: int, day: Date, ignore: int | None = None) -> int:
    """Top-three tasks a day holds. Done ones keep their place: they were that day's three."""
    query = select(func.count()).where(
        Task.user_id == uid,
        Task.date == day,
        Task.top_three.is_(True),
        Task.deleted_at.is_(None),
    )
    if ignore is not None:
        query = query.where(Task.id != ignore)
    return int(await db.scalar(query) or 0)


def _full(ctx: ToolContext, day: Date) -> Rejection:
    when = "" if day == ctx.today else f" for {day:%a} {day.day} {day:%b}"
    return Rejection("rule_violation:top_three_full", f"Your top three{when} is already full")


async def task_create(ctx: ToolContext, args: TaskCreateArgs) -> HandlerResult:
    day = ctx.check_date(args.date or ctx.today)
    if args.top_three and await _top_count(ctx.db, ctx.uid, day) >= TOP_THREE:
        raise _full(ctx, day)
    row = Task(
        user_id=ctx.uid,
        date=day,
        title=args.title,
        top_three=args.top_three,
        estimate_minutes=args.minutes,
        category=args.category,
    )
    return await create(ctx, row, "tasks", {"title": args.title})


async def task_update(ctx: ToolContext, args: TaskUpdateArgs) -> HandlerResult:
    """Changes only what differs, so the app can send its whole form."""
    row = await ctx.owned(Task, args.task_ref)
    wanted: dict[str, Any] = {}  # column -> value; None is a real value for the last two
    if args.title is not None:
        wanted["title"] = args.title
    if args.date is not None:
        wanted["date"] = ctx.check_date(args.date)
    if args.top_three is not None:
        wanted["top_three"] = args.top_three
    if args.minutes is not None:
        wanted["estimate_minutes"] = None if args.minutes == NO_MINUTES else args.minutes
    if args.category is not None:
        wanted["category"] = None if args.category == NO_CATEGORY else args.category
    changes = {k: v for k, v in wanted.items() if v != getattr(row, k)}
    if not changes:
        raise Rejection("no_change", "That task already looks like that")
    day = changes.get("date", row.date)
    top = changes.get("top_three", row.top_three)
    # A task joining a day's top three, by being starred or by moving there, needs a free place.
    if top and ("date" in changes or "top_three" in changes):
        if await _top_count(ctx.db, ctx.uid, day, ignore=row.id) >= TOP_THREE:
            raise _full(ctx, day)
    return await update(ctx, row, "tasks", {"title": changes.get("title", row.title)}, **changes)


async def task_complete(ctx: ToolContext, args: TaskRefArgs) -> HandlerResult:
    row = await ctx.owned(Task, args.task_ref)
    if row.completed_at is not None:
        raise Rejection("rule_violation:already_done", "That task is already done")
    row.completed_at = ctx.now
    await ctx.db.flush()
    inverse = [undo.update_op("tasks", row.id, {"completed_at": None}, {"completed_at": ctx.now})]
    return HandlerResult({"title": row.title}, inverse)


async def task_uncomplete(ctx: ToolContext, args: TaskRefArgs) -> HandlerResult:
    row = await ctx.owned(Task, args.task_ref)
    if row.completed_at is None:
        raise Rejection("rule_violation:not_done", "That task isn't done")
    before = row.completed_at
    row.completed_at = None
    await ctx.db.flush()
    inverse = [undo.update_op("tasks", row.id, {"completed_at": before}, {"completed_at": None})]
    return HandlerResult({"title": row.title}, inverse)


async def task_set_top_three(ctx: ToolContext, args: SetTopThreeArgs) -> HandlerResult:
    day = ctx.check_date(args.date)
    chosen = [await ctx.owned(Task, ref) for ref in args.task_refs]
    if any(t.date != day for t in chosen):
        raise Rejection("rule_violation:wrong_date", "Those tasks belong to another day")
    if len({t.id for t in chosen}) != len(chosen):
        raise Rejection("rule_violation:duplicate", "The same task was listed twice")
    current = list(
        await ctx.db.scalars(
            select(Task).where(Task.user_id == ctx.uid, Task.date == day, Task.deleted_at.is_(None))
        )
    )
    wanted = {t.id for t in chosen}
    inverse = []
    for row in current:
        target = row.id in wanted
        if row.top_three != target:
            inverse.append(
                undo.update_op("tasks", row.id, {"top_three": row.top_three}, {"top_three": target})
            )
            row.top_three = target
    await ctx.db.flush()
    return HandlerResult({"date": day.isoformat()}, inverse)


async def task_delete(ctx: ToolContext, args: TaskRefArgs) -> HandlerResult:
    row = await ctx.owned(Task, args.task_ref)
    return await soft_delete(ctx, row, "tasks", {"title": row.title})


async def _undo_keeps_top_three(db: AsyncSession, uid: int, ids: Iterable[int]) -> None:
    """Undo may move a task back, or restore it, into a day whose top three filled since."""
    days = await db.scalars(
        select(Task.date).where(
            Task.id.in_(list(ids)), Task.top_three.is_(True), Task.deleted_at.is_(None)
        )
    )
    for day in set(days):
        if await _top_count(db, uid, day) > TOP_THREE:
            raise undo.UndoRuleError(
                f"Can't undo; the top three for {day:%a} {day.day} {day:%b} is full now."
            )


undo.check_after("tasks", _undo_keeps_top_three)

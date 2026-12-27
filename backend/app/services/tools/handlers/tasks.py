from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field, model_validator
from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Task
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete

Category = Literal["work", "money", "health", "life", "home"]
Minutes = Annotated[int, Field(ge=5, le=480)]
TOP_THREE = 3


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
    minutes: Minutes | None = None
    category: Category | None = None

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


async def _top_count(ctx: ToolContext, day: Date, ignore: int | None = None) -> int:
    query = select(func.count()).where(
        Task.user_id == ctx.uid,
        Task.date == day,
        Task.top_three.is_(True),
        Task.deleted_at.is_(None),
    )
    if ignore is not None:
        query = query.where(Task.id != ignore)
    return int(await ctx.db.scalar(query) or 0)


async def task_create(ctx: ToolContext, args: TaskCreateArgs) -> HandlerResult:
    day = ctx.check_date(args.date or ctx.today)
    if args.top_three and await _top_count(ctx, day) >= TOP_THREE:
        raise Rejection("rule_violation:top_three_full", "Your top three is already full")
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
    row = await ctx.owned(Task, args.task_ref)
    cols = ("title", "date", "top_three", "estimate_minutes", "category")
    before = {c: getattr(row, c) for c in cols}
    day = ctx.check_date(args.date) if args.date else row.date
    top = row.top_three if args.top_three is None else args.top_three
    if top and (not row.top_three or day != row.date):
        if await _top_count(ctx, day, ignore=row.id) >= TOP_THREE:
            raise Rejection("rule_violation:top_three_full", "Your top three is already full")
    row.title = args.title or row.title
    row.date = day
    if args.top_three is not None:
        row.top_three = args.top_three
    if args.minutes is not None:
        row.estimate_minutes = args.minutes
    if args.category is not None:
        row.category = args.category
    await ctx.db.flush()
    after = {c: getattr(row, c) for c in cols}
    return HandlerResult({"title": row.title}, [undo.update_op("tasks", row.id, before, after)])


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

from collections.abc import Iterable
from datetime import date as Date
from typing import Literal

from pydantic import model_validator
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Goal, Habit, Jar, Milestone
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

MAX_GOALS = 12  # open ones: reached goals stay on the mountain without counting
MAX_MILESTONES = 20


class GoalCreateArgs(ToolArgs):
    name: text(80)  # type: ignore[valid-type]
    why: text(300) | None = None  # type: ignore[valid-type]
    target_date: Date | None = None
    first_step: text(120) | None = None  # type: ignore[valid-type]


class GoalUpdateArgs(ToolArgs):
    goal_ref: Ref
    name: text(80) | None = None  # type: ignore[valid-type]
    why: text(300) | None = None  # type: ignore[valid-type]
    target_date: Date | None = None
    notes: text(1000) | None = None  # type: ignore[valid-type]
    jar_ref: Ref | None = None
    habit_ref: Ref | None = None

    @model_validator(mode="after")
    def _something(self) -> "GoalUpdateArgs":
        if not self.model_dump(exclude={"goal_ref"}, exclude_none=True):
            raise ValueError("give at least one field to change")
        return self


class GoalRefArgs(ToolArgs):
    goal_ref: Ref


class GoalCompleteArgs(ToolArgs):
    goal_ref: Ref
    date: Date | None = None  # the day it was reached; today when not said


class MilestoneAddArgs(ToolArgs):
    goal_ref: Ref
    title: text(120)  # type: ignore[valid-type]


class MilestoneDoneArgs(ToolArgs):
    milestone_ref: Ref
    done: bool


class MilestoneMoveArgs(ToolArgs):
    milestone_ref: Ref
    direction: Literal["up", "down"]


class MilestoneRefArgs(ToolArgs):
    milestone_ref: Ref


async def _steps(ctx: ToolContext, goal_id: int) -> list[Milestone]:
    rows = await ctx.db.scalars(
        select(Milestone)
        .where(
            Milestone.user_id == ctx.uid,
            Milestone.goal_id == goal_id,
            Milestone.deleted_at.is_(None),
        )
        .order_by(Milestone.position, Milestone.id)
    )
    return list(rows)


async def _open_goals(db: AsyncSession, uid: int) -> int:
    count = await db.scalar(
        select(func.count()).where(
            Goal.user_id == uid, Goal.deleted_at.is_(None), Goal.completed_on.is_(None)
        )
    )
    return count or 0


def _goal_limit() -> Rejection:
    return Rejection(
        "rule_violation:goal_limit", f"You can work on up to {MAX_GOALS} goals at a time"
    )


async def goal_create(ctx: ToolContext, args: GoalCreateArgs) -> HandlerResult:
    if await _open_goals(ctx.db, ctx.uid) >= MAX_GOALS:
        raise _goal_limit()
    goal = Goal(user_id=ctx.uid, name=args.name, why=args.why, target_date=args.target_date)
    made = await create(ctx, goal, "goals", {"name": args.name})
    if args.first_step:
        step = Milestone(user_id=ctx.uid, goal_id=goal.id, title=args.first_step, position=1)
        made.inverse = (await create(ctx, step, "milestones", {})).inverse + made.inverse
    return made


async def goal_update(ctx: ToolContext, args: GoalUpdateArgs) -> HandlerResult:
    goal = await ctx.owned(Goal, args.goal_ref)
    changes = args.model_dump(exclude={"goal_ref", "jar_ref", "habit_ref"}, exclude_none=True)
    if args.jar_ref is not None:
        changes["jar_id"] = (await ctx.owned(Jar, args.jar_ref)).id
    if args.habit_ref is not None:
        changes["habit_id"] = (await ctx.owned(Habit, args.habit_ref, soft_delete=False)).id
    name = changes.get("name", goal.name)
    return await update(ctx, goal, "goals", {"name": name}, **changes)


async def goal_complete(ctx: ToolContext, args: GoalCompleteArgs) -> HandlerResult:
    """Reached: the goal stays, at the summit, with the day. A new day moves that day."""
    goal = await ctx.owned(Goal, args.goal_ref)
    day = args.date or ctx.today
    if day > ctx.today:
        raise Rejection("rule_violation:future_date", "A goal can't be reached on a day to come")
    if goal.completed_on == day:
        raise Rejection("rule_violation:no_change", "That goal is already completed")
    summary = {"name": goal.name, "date": day.isoformat()}
    return await update(ctx, goal, "goals", summary, completed_on=day)


async def goal_reopen(ctx: ToolContext, args: GoalRefArgs) -> HandlerResult:
    goal = await ctx.owned(Goal, args.goal_ref)
    if goal.completed_on is None:
        raise Rejection("rule_violation:no_change", "That goal isn't completed")
    if await _open_goals(ctx.db, ctx.uid) >= MAX_GOALS:
        raise _goal_limit()
    return await update(ctx, goal, "goals", {"name": goal.name}, completed_on=None)


async def goal_delete(ctx: ToolContext, args: GoalRefArgs) -> HandlerResult:
    goal = await ctx.owned(Goal, args.goal_ref)
    return await soft_delete(ctx, goal, "goals", {"name": goal.name})


async def _undo_keeps_goal_limit(db: AsyncSession, uid: int, ids: Iterable[int]) -> None:
    """Undoing a completion or a delete reopens a goal; never past the limit."""
    if await _open_goals(db, uid) > MAX_GOALS:
        raise undo.UndoRuleError(f"Can't undo; you're already working on {MAX_GOALS} goals.")


undo.check_after("goals", _undo_keeps_goal_limit)


async def milestone_add(ctx: ToolContext, args: MilestoneAddArgs) -> HandlerResult:
    goal = await ctx.owned(Goal, args.goal_ref)
    steps = await _steps(ctx, goal.id)
    if len(steps) >= MAX_MILESTONES:
        raise Rejection("rule_violation:step_limit", "That goal has enough steps already")
    position = max((s.position for s in steps), default=0) + 1
    row = Milestone(user_id=ctx.uid, goal_id=goal.id, title=args.title, position=position)
    return await create(ctx, row, "milestones", {"title": args.title, "goal": goal.name})


async def milestone_set_done(ctx: ToolContext, args: MilestoneDoneArgs) -> HandlerResult:
    row = await ctx.owned(Milestone, args.milestone_ref)
    if row.done == args.done:
        raise Rejection("rule_violation:no_change", "That step is already like that")
    summary = {"title": row.title, "state": "done" if args.done else "open"}
    day = ctx.today if args.done else None
    return await update(ctx, row, "milestones", summary, done=args.done, done_on=day)


async def milestone_move(ctx: ToolContext, args: MilestoneMoveArgs) -> HandlerResult:
    row = await ctx.owned(Milestone, args.milestone_ref)
    steps = await _steps(ctx, row.goal_id)
    at = steps.index(row)
    to = at - 1 if args.direction == "up" else at + 1
    if not 0 <= to < len(steps):
        raise Rejection("rule_violation:no_change", "It's already at that end")
    steps[at], steps[to] = steps[to], steps[at]
    inverse = []
    for position, step in enumerate(steps, 1):
        if step.position != position:
            inverse += (await update(ctx, step, "milestones", {}, position=position)).inverse
    return HandlerResult({"title": row.title}, inverse)


async def milestone_delete(ctx: ToolContext, args: MilestoneRefArgs) -> HandlerResult:
    row = await ctx.owned(Milestone, args.milestone_ref)
    return await soft_delete(ctx, row, "milestones", {"title": row.title})

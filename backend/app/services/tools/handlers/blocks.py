from datetime import date as Date
from datetime import datetime
from datetime import time as Time
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import model_validator
from sqlalchemy import select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm import auth_queries
from app.orm import day_queries as queries
from app.orm.models import Block
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import (
    LocalTime,
    add_minutes,
    create,
    hhmm,
    minutes_of,
    soft_delete,
)

BlockKind = Literal["focus", "habit", "free", "event"]


class BlockCreateArgs(ToolArgs):
    title: text(80)  # type: ignore[valid-type]
    date: Date
    start: LocalTime
    end: LocalTime
    kind: BlockKind


class BlockUpdateArgs(ToolArgs):
    block_ref: Ref
    title: text(80) | None = None  # type: ignore[valid-type]
    date: Date | None = None
    start: LocalTime | None = None
    end: LocalTime | None = None

    @model_validator(mode="after")
    def _something(self) -> "BlockUpdateArgs":
        if not any((self.title, self.date, self.start, self.end)):
            raise ValueError("give at least one field to change")
        return self


class BlockDeleteArgs(ToolArgs):
    block_ref: Ref


class BlockShiftArgs(ToolArgs):
    date: Date
    minutes: int
    from_time: LocalTime

    @model_validator(mode="after")
    def _range(self) -> "BlockShiftArgs":
        if not 5 <= self.minutes <= 180:
            raise ValueError("minutes must be 5 to 180")
        return self


async def _check_fit(ctx: ToolContext, day: Date, start: Time, end: Time, ignore: set[int]) -> None:
    if end <= start:
        raise Rejection("rule_violation:bad_range", "A block must end after it starts")
    rows = await ctx.db.scalars(
        select(Block).where(Block.user_id == ctx.uid, Block.date == day, Block.deleted_at.is_(None))
    )
    for other in rows:
        if other.id not in ignore and other.start < end and other.end > start:
            raise Rejection("rule_violation:overlap", f"That overlaps {other.title}")


async def block_create(ctx: ToolContext, args: BlockCreateArgs) -> HandlerResult:
    ctx.check_date(args.date)
    await _check_fit(ctx, args.date, args.start, args.end, set())
    row = Block(
        user_id=ctx.uid,
        date=args.date,
        start=args.start,
        end=args.end,
        title=args.title,
        kind=args.kind,
    )
    summary = {"title": args.title, "start": hhmm(args.start), "end": hhmm(args.end)}
    return await create(ctx, row, "blocks", summary)


async def block_update(ctx: ToolContext, args: BlockUpdateArgs) -> HandlerResult:
    row = await ctx.owned(Block, args.block_ref)
    before = {"date": row.date, "start": row.start, "end": row.end, "title": row.title}
    day = args.date or row.date
    ctx.check_date(day)
    start = args.start or row.start
    end = args.end or row.end
    if args.start and not args.end:  # keep the duration
        moved = add_minutes(args.start, minutes_of(row.end) - minutes_of(row.start))
        if moved is None:
            raise Rejection("rule_violation:past_midnight", "That would run past midnight")
        end = moved
    await _check_fit(ctx, day, start, end, {row.id})
    row.date, row.start, row.end, row.title = day, start, end, args.title or row.title
    await ctx.db.flush()
    after = {"date": row.date, "start": row.start, "end": row.end, "title": row.title}
    return HandlerResult(
        {"title": row.title, "start": hhmm(start), "end": hhmm(end)},
        [undo.update_op("blocks", row.id, before, after)],
    )


async def block_delete(ctx: ToolContext, args: BlockDeleteArgs) -> HandlerResult:
    row = await ctx.owned(Block, args.block_ref)
    return await soft_delete(ctx, row, "blocks", {"title": row.title})


async def block_shift(ctx: ToolContext, args: BlockShiftArgs) -> HandlerResult:
    """Running late: push every block that starts at or after `from_time` later."""
    ctx.check_date(args.date)
    rows = list(
        await ctx.db.scalars(
            select(Block)
            .where(
                Block.user_id == ctx.uid,
                Block.date == args.date,
                Block.deleted_at.is_(None),
                Block.start >= args.from_time,
            )
            .order_by(Block.start)
        )
    )
    if not rows:
        raise Rejection("rule_violation:nothing_to_shift", "No blocks left to move")
    inverse = []
    for row in rows:
        start = add_minutes(row.start, args.minutes)
        end = add_minutes(row.end, args.minutes)
        if start is None or end is None:
            raise Rejection("rule_violation:past_midnight", "That would run past midnight")
        before = {"start": row.start, "end": row.end}
        row.start, row.end = start, end
        inverse.append(undo.update_op("blocks", row.id, before, {"start": start, "end": end}))
    await ctx.db.flush()
    return HandlerResult({"count": len(rows), "minutes": args.minutes}, inverse)


class DayPlanArgs(ToolArgs):
    date: Date


def _round_up(minutes: int) -> int:
    return max(30, -(-minutes // 15) * 15)


async def day_plan(ctx: ToolContext, args: DayPlanArgs) -> HandlerResult:
    """Put the day's open tasks into free time: top three first, then the longest."""
    day = ctx.check_date(args.date)
    if day < ctx.today:
        raise Rejection("rule_violation:in_the_past", "That day is over")
    targets = (await auth_queries.get_settings_row(ctx.db, ctx.uid)).targets_json
    first = minutes_of(Time.fromisoformat(targets.get("day_start") or "08:00"))
    last = minutes_of(Time.fromisoformat(targets.get("day_end") or "21:00"))
    if day == ctx.today:
        now = datetime.now(ZoneInfo(ctx.user.timezone))
        first = max(first, -(-(now.hour * 60 + now.minute) // 15) * 15)

    blocks = list(await queries.blocks(ctx.db, ctx.uid, day))
    busy = [(minutes_of(b.start), minutes_of(b.end)) for b in blocks]
    events = await queries.events_between(ctx.db, ctx.uid, day, day)
    for event in events:
        if event.start:
            start = minutes_of(event.start)
            busy.append((start, minutes_of(event.end) if event.end else start + 60))
    placed_titles = {b.title for b in blocks}
    open_tasks = [
        t
        for t in await queries.tasks(ctx.db, ctx.uid, day)
        if t.completed_at is None and t.title[:80] not in placed_titles
    ]
    short = [t for t in open_tasks if (t.estimate_minutes or 30) <= 15 and not t.top_three]
    jobs: list[tuple[bool, int, str]] = []
    if "Quick jobs" in placed_titles:
        open_tasks = [t for t in open_tasks if t not in short]
    elif len(short) >= 2:
        jobs.append((False, sum(t.estimate_minutes or 0 for t in short), "Quick jobs"))
        open_tasks = [t for t in open_tasks if t not in short]
    jobs += [(t.top_three, t.estimate_minutes or 30, t.title[:80]) for t in open_tasks]
    jobs.sort(key=lambda j: (not j[0], -j[1]))

    inverse: list[undo.Op] = []
    placed = 0
    for _, estimate, title in jobs:
        length, start = _round_up(estimate), first
        for taken_from, taken_to in sorted(busy):
            if start + length <= taken_from:
                break
            start = max(start, taken_to)
        if start + length > last:
            continue
        busy.append((start, start + length))
        row = Block(
            user_id=ctx.uid,
            date=day,
            start=Time(start // 60, start % 60),
            end=Time((start + length) // 60, (start + length) % 60),
            title=title,
            kind="focus",
        )
        inverse += (await create(ctx, row, "blocks", {})).inverse
        placed += 1
    if not placed:
        raise Rejection("rule_violation:nothing_to_plan", "Nothing left to place in your free time")
    return HandlerResult({"count": placed, "left": len(jobs) - placed}, inverse)

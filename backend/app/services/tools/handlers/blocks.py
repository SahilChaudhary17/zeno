from datetime import date as Date
from datetime import time as Time
from typing import Literal

from pydantic import model_validator
from sqlalchemy import select

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Block
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import (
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
    start: Time
    end: Time
    kind: BlockKind


class BlockUpdateArgs(ToolArgs):
    block_ref: Ref
    title: text(80) | None = None  # type: ignore[valid-type]
    date: Date | None = None
    start: Time | None = None
    end: Time | None = None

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
    from_time: Time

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

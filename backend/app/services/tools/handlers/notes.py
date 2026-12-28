from datetime import date as Date
from typing import Literal

from sqlalchemy import func, select

from app.custom_types.tools import HandlerResult, Rejection, ToolArgs, text
from app.orm.models import DayClose, Gratitude, JournalEntry, Note
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create

GRATITUDE_PER_DAY = 3


class NoteAddArgs(ToolArgs):
    text: text(500)  # type: ignore[valid-type]


class GratitudeAddArgs(ToolArgs):
    text: text(200)  # type: ignore[valid-type]
    date: Date


JOURNAL_MAX = 12_000


class JournalWriteArgs(ToolArgs):
    text: text(JOURNAL_MAX)  # type: ignore[valid-type]
    date: Date
    mode: Literal["append", "replace"] = "append"


class GratitudeRefArgs(ToolArgs):
    gratitude_id: int


class DayCloseArgs(ToolArgs):
    date: Date


class NoArgs(ToolArgs):
    pass


async def close_day_start(ctx: ToolContext, args: NoArgs) -> HandlerResult:
    return HandlerResult({})  # writes nothing: the companion starts the flow


async def note_add(ctx: ToolContext, args: NoteAddArgs) -> HandlerResult:
    return await create(ctx, Note(user_id=ctx.uid, text=args.text), "notes", {})


async def gratitude_add(ctx: ToolContext, args: GratitudeAddArgs) -> HandlerResult:
    ctx.check_date(args.date)
    count = await ctx.db.scalar(
        select(func.count()).where(Gratitude.user_id == ctx.uid, Gratitude.date == args.date)
    )
    if (count or 0) >= GRATITUDE_PER_DAY:
        raise Rejection("rule_violation:gratitude_full", "Three is the limit for one day")
    row = Gratitude(user_id=ctx.uid, date=args.date, text=args.text)
    return await create(ctx, row, "gratitude", {})


async def gratitude_delete(ctx: ToolContext, args: GratitudeRefArgs) -> HandlerResult:
    row = await ctx.owned(Gratitude, args.gratitude_id, soft_delete=False)
    inverse = [undo.insert_op("gratitude", {"date": row.date, "text": row.text})]
    await ctx.db.delete(row)
    await ctx.db.flush()
    return HandlerResult({}, inverse)


async def journal_write(ctx: ToolContext, args: JournalWriteArgs) -> HandlerResult:
    ctx.check_date(args.date)
    row = await ctx.db.scalar(
        select(JournalEntry).where(JournalEntry.user_id == ctx.uid, JournalEntry.date == args.date)
    )
    if row is None:
        entry = JournalEntry(user_id=ctx.uid, date=args.date, text=args.text)
        return await create(ctx, entry, "journal_entries", {}, reused=True)
    new = args.text if args.mode == "replace" else f"{row.text}\n{args.text}"
    if len(new) > JOURNAL_MAX:
        raise Rejection("rule_violation:journal_full", "That day's journal entry is full")
    before = {"text": row.text, "updated_at": row.updated_at}
    row.text, row.updated_at = new, ctx.now
    await ctx.db.flush()
    after = {"text": new, "updated_at": ctx.now}
    return HandlerResult({}, [undo.update_op("journal_entries", row.id, before, after)])


async def day_close(ctx: ToolContext, args: DayCloseArgs) -> HandlerResult:
    ctx.check_date(args.date)
    if await ctx.db.scalar(
        select(DayClose.id).where(DayClose.user_id == ctx.uid, DayClose.date == args.date)
    ):
        raise Rejection("rule_violation:already_closed", "That day is already closed")
    row = DayClose(user_id=ctx.uid, date=args.date, closed_at=ctx.now)
    return await create(ctx, row, "day_closes", {})

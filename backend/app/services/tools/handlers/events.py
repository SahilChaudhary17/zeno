from datetime import UTC, datetime, timedelta
from datetime import date as Date
from datetime import time as Time
from typing import Literal
from zoneinfo import ZoneInfo

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Event, Reminder
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete


class EventCreateArgs(ToolArgs):
    title: text(80)  # type: ignore[valid-type]
    date: Date
    kind: Literal["trip", "birthday", "other"]


class EventDeleteArgs(ToolArgs):
    event_ref: Ref


class ReminderCreateArgs(ToolArgs):
    text: text(120)  # type: ignore[valid-type]
    date: Date
    time: Time


async def event_create(ctx: ToolContext, args: EventCreateArgs) -> HandlerResult:
    row = Event(user_id=ctx.uid, date=args.date, title=args.title, kind=args.kind)
    return await create(ctx, row, "events", {"title": args.title, "date": args.date.isoformat()})


async def event_delete(ctx: ToolContext, args: EventDeleteArgs) -> HandlerResult:
    row = await ctx.owned(Event, args.event_ref)
    return await soft_delete(ctx, row, "events", {"title": row.title})


async def reminder_create(ctx: ToolContext, args: ReminderCreateArgs) -> HandlerResult:
    local = datetime.combine(args.date, args.time, tzinfo=ZoneInfo(ctx.user.timezone))
    at = local.astimezone(UTC).replace(tzinfo=None)
    if at <= ctx.now:
        raise Rejection("rule_violation:in_the_past", "A reminder has to be in the future")
    if at > ctx.now + timedelta(days=30):
        raise Rejection("rule_violation:too_far", "Reminders can be at most 30 days ahead")
    row = Reminder(user_id=ctx.uid, text=args.text, at=at)
    summary = {"text": args.text, "at": f"{args.date.isoformat()} {args.time.strftime('%H:%M')}"}
    return await create(ctx, row, "reminders", summary)

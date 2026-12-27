from datetime import UTC, datetime, timedelta
from datetime import date as Date
from datetime import time as Time
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import model_validator

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Event, Reminder
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import LocalTime, create, soft_delete, update

EventCategory = Literal["work", "me", "family", "health", "money", "trips"]


def _check_times(start: Time | None, end: Time | None) -> None:
    if end and (not start or end <= start):
        raise Rejection("rule_violation:bad_range", "An event must end after it starts")


class EventCreateArgs(ToolArgs):
    title: text(80)  # type: ignore[valid-type]
    date: Date
    kind: Literal["trip", "birthday", "other"]
    start: LocalTime | None = None
    end: LocalTime | None = None
    category: EventCategory | None = None


class EventUpdateArgs(ToolArgs):
    event_ref: Ref
    title: text(80) | None = None  # type: ignore[valid-type]
    date: Date | None = None
    start: LocalTime | None = None
    end: LocalTime | None = None
    category: EventCategory | None = None

    @model_validator(mode="after")
    def _something(self) -> "EventUpdateArgs":
        if not any((self.title, self.date, self.start, self.end, self.category)):
            raise ValueError("give at least one field to change")
        return self


class EventDeleteArgs(ToolArgs):
    event_ref: Ref


class ReminderCreateArgs(ToolArgs):
    text: text(120)  # type: ignore[valid-type]
    date: Date
    time: LocalTime


async def event_create(ctx: ToolContext, args: EventCreateArgs) -> HandlerResult:
    _check_times(args.start, args.end)
    row = Event(
        user_id=ctx.uid,
        date=args.date,
        title=args.title,
        kind=args.kind,
        start=args.start,
        end=args.end,
        category=args.category,
    )
    return await create(ctx, row, "events", {"title": args.title, "date": args.date.isoformat()})


async def event_update(ctx: ToolContext, args: EventUpdateArgs) -> HandlerResult:
    row = await ctx.owned(Event, args.event_ref)
    changes = args.model_dump(exclude={"event_ref"}, exclude_none=True)
    _check_times(changes.get("start", row.start), changes.get("end", row.end))
    title = changes.get("title", row.title)
    day = changes.get("date", row.date).isoformat()
    return await update(ctx, row, "events", {"title": title, "date": day}, **changes)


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

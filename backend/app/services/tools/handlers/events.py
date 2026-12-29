from datetime import UTC, datetime, timedelta
from datetime import date as Date
from datetime import time as Time
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import model_validator

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.custom_types.tools import text as short_text  # for a field that is itself `text`
from app.orm.models import Event, Reminder
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import LocalTime, create, soft_delete, update

EventCategory = Literal["work", "me", "family", "health", "money", "trips"]

MEETING_MINUTES = 30  # how long a meeting lasts when no length was said


def _check_times(start: Time | None, end: Time | None) -> None:
    if end and (not start or end <= start):
        raise Rejection("rule_violation:bad_range", "An event must end after it starts")


def _later(start: Time, minutes: int) -> Time | None:
    """That many minutes on, stopping at the end of the day."""
    total = min(start.hour * 60 + start.minute + minutes, 23 * 60 + 59)
    later = Time(total // 60, total % 60)
    return later if later > start else None


def _minutes(start: Time, end: Time) -> int:
    return (end.hour - start.hour) * 60 + end.minute - start.minute


def _when(day: Date, start: Time | None, end: Time | None) -> str:
    if not start:
        return day.isoformat()
    until = f"–{end:%H:%M}" if end else ""
    return f"{day.isoformat()}, {start:%H:%M}{until}"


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


class TripCompleteArgs(ToolArgs):
    event_ref: Ref
    date: Date | None = None  # the day it ended; today when not said


class TripRefArgs(ToolArgs):
    event_ref: Ref


class CalendarSyncArgs(ToolArgs):
    pass


class ReminderCreateArgs(ToolArgs):
    text: text(120)  # type: ignore[valid-type]
    date: Date
    time: LocalTime


class ReminderRefArgs(ToolArgs):
    reminder_ref: Ref


class ReminderUpdateArgs(ReminderRefArgs):
    text: short_text(120) | None = None  # type: ignore[valid-type]
    date: Date | None = None
    time: LocalTime | None = None

    @model_validator(mode="after")
    def _something(self) -> "ReminderUpdateArgs":
        if not any((self.text, self.date, self.time)):
            raise ValueError("give at least one field to change")
        return self


async def event_create(ctx: ToolContext, args: EventCreateArgs) -> HandlerResult:
    end = args.end
    if args.kind == "other" and args.start and not end:
        end = _later(args.start, MEETING_MINUTES)
    _check_times(args.start, end)
    row = Event(
        user_id=ctx.uid,
        date=args.date,
        title=args.title,
        kind=args.kind,
        start=args.start,
        end=end,
        category=args.category,
    )
    summary = {"title": args.title, "when": _when(args.date, args.start, end)}
    return await create(ctx, row, "events", summary)


async def event_update(ctx: ToolContext, args: EventUpdateArgs) -> HandlerResult:
    row = await ctx.owned(Event, args.event_ref)
    changes = args.model_dump(exclude={"event_ref"}, exclude_none=True)
    # A new start takes the end with it, so the length stays the same.
    if "start" in changes and "end" not in changes and row.start and row.end:
        changes["end"] = _later(changes["start"], _minutes(row.start, row.end))
    _check_times(changes.get("start", row.start), changes.get("end", row.end))
    # Zeno's edit wins: Google no longer changes it. A new category alone isn't such an edit,
    # so correcting Sarvam's pick keeps the event following Google.
    if row.source == "google" and changes.keys() - {"category"}:
        changes["edited_at"] = ctx.now
    title = changes.get("title", row.title)
    when = _when(
        changes.get("date", row.date),
        changes.get("start", row.start),
        changes.get("end", row.end),
    )
    return await update(ctx, row, "events", {"title": title, "when": when}, **changes)


async def event_delete(ctx: ToolContext, args: EventDeleteArgs) -> HandlerResult:
    row = await ctx.owned(Event, args.event_ref)
    return await soft_delete(ctx, row, "events", {"title": row.title})


async def calendar_sync(ctx: ToolContext, args: CalendarSyncArgs) -> HandlerResult:
    """Never runs here: the companion syncs beside the executor, whose batch can't wait on
    Google or hold a sync's own commits."""
    raise Rejection("rule_violation:not_here", "The calendar syncs from the companion")


async def _trip(ctx: ToolContext, ref: Ref) -> Event:
    row = await ctx.owned(Event, ref)
    if row.kind != "trip":
        raise Rejection("rule_violation:not_a_trip", "Only a trip can be completed")
    return row


async def trip_complete(ctx: ToolContext, args: TripCompleteArgs) -> HandlerResult:
    """Back home: the trip leaves the countdown and joins the completed ones."""
    row = await _trip(ctx, args.event_ref)
    day = args.date or ctx.today
    if day > ctx.today:
        raise Rejection("rule_violation:future_date", "A trip can't end on a day to come")
    if day < row.date:
        raise Rejection("rule_violation:bad_range", "A trip can't end before it starts")
    if row.completed_on == day:
        raise Rejection("rule_violation:no_change", "That trip is already completed")
    summary = {"title": row.title, "date": day.isoformat()}
    return await update(ctx, row, "events", summary, completed_on=day)


async def trip_reopen(ctx: ToolContext, args: TripRefArgs) -> HandlerResult:
    row = await _trip(ctx, args.event_ref)
    if row.completed_on is None:
        raise Rejection("rule_violation:no_change", "That trip isn't completed")
    return await update(ctx, row, "events", {"title": row.title}, completed_on=None)


def _reminder_time(ctx: ToolContext, on: Date, at_time: Time) -> datetime:
    """The local day and time as naive UTC, if a reminder may be set then."""
    local = datetime.combine(on, at_time, tzinfo=ZoneInfo(ctx.user.timezone))
    at = local.astimezone(UTC).replace(tzinfo=None)
    if at <= ctx.now:
        raise Rejection("rule_violation:in_the_past", "A reminder has to be in the future")
    if at > ctx.now + timedelta(days=30):
        raise Rejection("rule_violation:too_far", "Reminders can be at most 30 days ahead")
    return at


async def reminder_update(ctx: ToolContext, args: ReminderUpdateArgs) -> HandlerResult:
    row = await ctx.owned(Reminder, args.reminder_ref)
    was = row.at.replace(tzinfo=UTC).astimezone(ZoneInfo(ctx.user.timezone))
    on, at_time = args.date or was.date(), args.time or was.time()
    changes: dict[str, object] = {"text": args.text or row.text}
    if args.date or args.time:
        changes |= {"at": _reminder_time(ctx, on, at_time), "fired_at": None}
    summary = {"text": changes["text"], "at": f"{on.isoformat()} {at_time.strftime('%H:%M')}"}
    return await update(ctx, row, "reminders", summary, **changes)


async def reminder_delete(ctx: ToolContext, args: ReminderRefArgs) -> HandlerResult:
    row = await ctx.owned(Reminder, args.reminder_ref)
    return await soft_delete(ctx, row, "reminders", {"text": row.text})


async def reminder_create(ctx: ToolContext, args: ReminderCreateArgs) -> HandlerResult:
    at = _reminder_time(ctx, args.date, args.time)
    row = Reminder(user_id=ctx.uid, text=args.text, at=at)
    summary = {"text": args.text, "at": f"{args.date.isoformat()} {args.time.strftime('%H:%M')}"}
    return await create(ctx, row, "reminders", summary)

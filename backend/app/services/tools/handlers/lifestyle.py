"""Yoga, running, study and travel tools."""

from datetime import date as Date
from datetime import time as Time
from itertools import pairwise
from math import hypot
from typing import Annotated, Any, Literal

from pydantic import Field, model_validator
from sqlalchemy import func, select

from app.custom_types.tools import MAX_MONEY, HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Event, Practice, Pref, Stop, Subject
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

Pose = Literal[
    "mountain", "cat_cow", "down_dog", "low_lunge", "warrior", "triangle", "child", "bridge"
]
PracticeKind = Literal["yoga", "breathing", "study", "run"]
Distance = Literal["5k", "10k", "half", "marathon"]
Mode = Literal["walk", "transit", "taxi"]
# Monday first; `athlete.move_run` swaps two days.
DEFAULT_WEEK = ["rest", "intervals", "easy", "tempo", "rest", "easy", "long"]
MAP_EDGE = 1000  # hundredths of a km
MAX_STOPS_A_DAY = 12

Weekday = Annotated[int, Field(ge=0, le=6)]


class YogaFlowArgs(ToolArgs):
    poses: Annotated[list[Pose], Field(min_length=1, max_length=16)]


class PracticeArgs(ToolArgs):
    kind: PracticeKind
    minutes: Annotated[int, Field(ge=1, le=600)]
    date: Date


class GoalTimeArgs(ToolArgs):
    distance: Distance
    minutes: Annotated[int, Field(ge=12, le=480)]


class MoveRunArgs(ToolArgs):
    from_day: Weekday
    to_day: Weekday


class SubjectAddArgs(ToolArgs):
    name: text(60)  # type: ignore[valid-type]
    exam_date: Date | None = None
    weekday: Weekday | None = None
    class_time: Time | None = None


class SubjectRefArgs(ToolArgs):
    subject_ref: Ref


class StopAddArgs(ToolArgs):
    event_ref: Ref
    day_no: Annotated[int, Field(ge=1, le=14)]
    name: text(80)  # type: ignore[valid-type]
    stay_minutes: Annotated[int, Field(ge=10, le=720)] = 60
    x: Annotated[int, Field(ge=0, le=MAP_EDGE)]
    y: Annotated[int, Field(ge=0, le=MAP_EDGE)]
    mode: Mode = "walk"


class StopRefArgs(ToolArgs):
    stop_ref: Ref


class StopUpdateArgs(ToolArgs):
    stop_ref: Ref
    stay_minutes: Annotated[int, Field(ge=10, le=720)] | None = None
    mode: Mode | None = None
    direction: Literal["up", "down"] | None = None

    @model_validator(mode="after")
    def _something(self) -> "StopUpdateArgs":
        if not (self.stay_minutes or self.mode or self.direction):
            raise ValueError("give at least one field to change")
        return self


class RouteArgs(ToolArgs):
    event_ref: Ref
    day_no: Annotated[int, Field(ge=1, le=14)]


class TripBudgetArgs(ToolArgs):
    event_ref: Ref
    amount_minor: Annotated[int, Field(ge=0, le=MAX_MONEY)]


async def _set_pref(
    ctx: ToolContext, key: str, value: dict[str, Any], summary: dict[str, Any]
) -> HandlerResult:
    row = await ctx.db.scalar(select(Pref).where(Pref.user_id == ctx.uid, Pref.key == key))
    if row is None:
        pref = Pref(user_id=ctx.uid, key=key, value_json=value)
        return await create(ctx, pref, "prefs", summary, reused=True)
    return await update(ctx, row, "prefs", summary, value_json=value)


async def _pref(ctx: ToolContext, key: str) -> dict[str, Any]:
    row = await ctx.db.scalar(select(Pref).where(Pref.user_id == ctx.uid, Pref.key == key))
    return dict(row.value_json) if row else {}


async def yoga_set_flow(ctx: ToolContext, args: YogaFlowArgs) -> HandlerResult:
    return await _set_pref(ctx, "yoga", {"poses": list(args.poses)}, {"count": len(args.poses)})


async def practice_log(ctx: ToolContext, args: PracticeArgs) -> HandlerResult:
    ctx.check_date(args.date)
    total = await ctx.db.scalar(
        select(func.coalesce(func.sum(Practice.minutes), 0)).where(
            Practice.user_id == ctx.uid, Practice.date == args.date
        )
    )
    if int(total or 0) + args.minutes > 960:
        raise Rejection("rule_violation:daily_cap", "That's more practice than a day holds")
    row = Practice(user_id=ctx.uid, date=args.date, kind=args.kind, minutes=args.minutes)
    return await create(ctx, row, "practices", {"kind": args.kind, "minutes": args.minutes})


async def athlete_set_goal(ctx: ToolContext, args: GoalTimeArgs) -> HandlerResult:
    value = {"week": DEFAULT_WEEK} | await _pref(ctx, "athlete")
    value |= {"distance": args.distance, "minutes": args.minutes}
    summary = {"distance": args.distance, "minutes": args.minutes}
    return await _set_pref(ctx, "athlete", value, summary)


async def athlete_move_run(ctx: ToolContext, args: MoveRunArgs) -> HandlerResult:
    value: dict[str, Any] = {"distance": "5k", "minutes": 30, "week": DEFAULT_WEEK}
    value |= await _pref(ctx, "athlete")
    week: list[str] = list(value["week"])
    if week[args.from_day] == week[args.to_day]:
        raise Rejection("rule_violation:no_change", "Those days already have the same run")
    week[args.from_day], week[args.to_day] = week[args.to_day], week[args.from_day]
    return await _set_pref(ctx, "athlete", value | {"week": week}, {})


async def subject_add(ctx: ToolContext, args: SubjectAddArgs) -> HandlerResult:
    row = Subject(user_id=ctx.uid, **args.model_dump())
    return await create(ctx, row, "subjects", {"name": args.name})


async def subject_delete(ctx: ToolContext, args: SubjectRefArgs) -> HandlerResult:
    row = await ctx.owned(Subject, args.subject_ref)
    return await soft_delete(ctx, row, "subjects", {"name": row.name})


async def _trip(ctx: ToolContext, ref: Ref) -> Event:
    event = await ctx.owned(Event, ref)
    if event.kind != "trip":
        raise Rejection("rule_violation:not_a_trip", "That event isn't a trip")
    return event


async def _route(ctx: ToolContext, event_id: int, day_no: int) -> list[Stop]:
    rows = await ctx.db.scalars(
        select(Stop)
        .where(
            Stop.user_id == ctx.uid,
            Stop.event_id == event_id,
            Stop.day_no == day_no,
            Stop.deleted_at.is_(None),
        )
        .order_by(Stop.position, Stop.id)
    )
    return list(rows)


def route_km(stops: list[Stop]) -> float:
    """Straight lines x 1.25, the usual detour allowance."""
    return sum(hypot(a.x - b.x, a.y - b.y) for a, b in pairwise(stops)) * 1.25 / 100


async def _renumber(ctx: ToolContext, stops: list[Stop]) -> list[dict[str, Any]]:
    inverse = []
    for position, stop in enumerate(stops, 1):
        if stop.position != position:
            inverse += (await update(ctx, stop, "stops", {}, position=position)).inverse
    return inverse


async def stop_add(ctx: ToolContext, args: StopAddArgs) -> HandlerResult:
    event = await _trip(ctx, args.event_ref)
    stops = await _route(ctx, event.id, args.day_no)
    if len(stops) >= MAX_STOPS_A_DAY:
        raise Rejection("rule_violation:day_full", "That day has enough stops")
    values = args.model_dump(exclude={"event_ref"})
    position = max((s.position for s in stops), default=0) + 1
    row = Stop(user_id=ctx.uid, event_id=event.id, position=position, **values)
    return await create(ctx, row, "stops", {"name": args.name, "day": args.day_no})


async def stop_update(ctx: ToolContext, args: StopUpdateArgs) -> HandlerResult:
    stop = await ctx.owned(Stop, args.stop_ref)
    inverse = []
    changes = args.model_dump(include={"stay_minutes", "mode"}, exclude_none=True)
    if changes:
        inverse += (await update(ctx, stop, "stops", {}, **changes)).inverse
    if args.direction:
        stops = await _route(ctx, stop.event_id, stop.day_no)
        at = stops.index(stop)
        to = at - 1 if args.direction == "up" else at + 1
        if not 0 <= to < len(stops):
            raise Rejection("rule_violation:no_change", "It's already at that end of the day")
        stops[at], stops[to] = stops[to], stops[at]
        inverse += await _renumber(ctx, stops)
    return HandlerResult({"name": stop.name}, inverse)


async def stop_delete(ctx: ToolContext, args: StopRefArgs) -> HandlerResult:
    row = await ctx.owned(Stop, args.stop_ref)
    return await soft_delete(ctx, row, "stops", {"name": row.name})


def shortest(stops: list[Stop]) -> list[Stop]:
    """Nearest neighbour from the first stop. Good enough for a dozen places."""
    if len(stops) < 3:
        return stops
    order, left = [stops[0]], stops[1:]
    while left:
        last = order[-1]
        order.append(min(left, key=lambda s: hypot(s.x - last.x, s.y - last.y)))
        left.remove(order[-1])
    return order if route_km(order) < route_km(stops) else stops


async def stop_optimize(ctx: ToolContext, args: RouteArgs) -> HandlerResult:
    event = await _trip(ctx, args.event_ref)
    stops = await _route(ctx, event.id, args.day_no)
    order = shortest(stops)
    saved = route_km(stops) - route_km(order)
    if saved < 0.05:
        raise Rejection("rule_violation:no_change", "That route is already about the shortest")
    return HandlerResult({"km": f"{saved:.1f}"}, await _renumber(ctx, order))


async def trip_set_budget(ctx: ToolContext, args: TripBudgetArgs) -> HandlerResult:
    event = await _trip(ctx, args.event_ref)
    return await update(
        ctx, event, "events", {"title": event.title}, budget_minor=args.amount_minor
    )

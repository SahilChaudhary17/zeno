from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Event, Goal, Habit, Jar, ListItem, Milestone, Task, User
from app.services.pages.common import days, out, outs, owned, today_of

TRIP_DAYS_BACK = 30  # a trip this recent stays on the list until it is marked done
DONE_TRIPS = 10


def progress(goal: Goal, steps: list[Milestone], jar: Jar | None) -> int:
    """How far along, 0 to 100: reached is 100; a linked jar's savings, else the steps done."""
    if goal.completed_on:
        return 100
    if jar:
        return round(min(jar.saved_minor / jar.target_minor, 1) * 100)
    return round(sum(s.done for s in steps) * 100 / len(steps)) if steps else 0


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    jars = {j.id: j for j in await owned(db, Jar, uid)}
    habits = await owned(db, Habit, uid, Habit.archived_at.is_(None))
    steps = await owned(db, Milestone, uid, order=(Milestone.position, Milestone.id))
    goals = []
    # Open goals first, then the reached ones, latest first.
    rows = await owned(db, Goal, uid)
    rows.sort(key=lambda g: (g.completed_on is not None, -(g.completed_on or today).toordinal()))
    for goal in rows:
        mine = [s for s in steps if s.goal_id == goal.id]
        jar = jars.get(goal.jar_id or 0)
        percent = progress(goal, mine, jar)
        left = sum(not s.done for s in mine)
        days_left = (
            (goal.target_date - today).days if goal.target_date and not goal.completed_on else None
        )
        goals.append(
            out(
                goal,
                milestones=outs(mine),
                percent=percent,
                days_left=days_left,
                pace_days=days_left // left if days_left and days_left > 0 and left else None,
                done_this_month=sum(
                    1
                    for s in mine
                    if s.done_on and (s.done_on.year, s.done_on.month) == (today.year, today.month)
                ),
            )
        )
    items = await owned(db, ListItem, uid, ListItem.list_name == "packing")
    # Trips to come, and those just over that nobody has marked done yet.
    since = today - timedelta(days=TRIP_DAYS_BACK)
    trip = Event.kind == "trip"
    trips = [
        out(t, packing=outs(i for i in items if i.event_id == t.id))
        for t in await owned(
            db,
            Event,
            uid,
            trip,
            Event.completed_on.is_(None),
            Event.date >= since,
            order=(Event.date,),
        )
    ]
    done_trips = await owned(
        db, Event, uid, trip, Event.completed_on.is_not(None), order=(Event.completed_on.desc(),)
    )
    monday = today - timedelta(days=today.weekday())
    week = days(monday, 7)
    tasks = await owned(db, Task, uid, Task.date >= week[0], Task.date <= week[-1])
    return {
        "today": today.isoformat(),
        "goals": goals,
        "jars": [{"id": j.id, "name": j.name} for j in jars.values()],
        "habits": [{"id": h.id, "name": h.name} for h in habits],
        "trips": trips,
        "completed_trips": outs(done_trips[:DONE_TRIPS]),
        "week": [d.isoformat() for d in week],
        "tasks": [out(t, done=t.completed_at is not None) for t in tasks],
    }

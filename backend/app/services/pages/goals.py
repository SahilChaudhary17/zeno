from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Event, Goal, Habit, Jar, ListItem, Milestone, Task, User
from app.services.pages.common import days, out, outs, owned, today_of


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    jars = {j.id: j for j in await owned(db, Jar, uid)}
    habits = await owned(db, Habit, uid, Habit.archived_at.is_(None))
    steps = await owned(db, Milestone, uid, order=(Milestone.position, Milestone.id))
    goals = []
    for goal in await owned(db, Goal, uid):
        mine = [s for s in steps if s.goal_id == goal.id]
        jar = jars.get(goal.jar_id or 0)
        if jar:
            percent = round(min(jar.saved_minor / jar.target_minor, 1) * 100)
        else:
            percent = round(sum(s.done for s in mine) * 100 / len(mine)) if mine else 0
        left = sum(not s.done for s in mine)
        days_left = (goal.target_date - today).days if goal.target_date else None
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
    trips = []
    items = await owned(db, ListItem, uid, ListItem.list_name == "packing")
    for trip in await owned(
        db, Event, uid, Event.kind == "trip", Event.date >= today, order=(Event.date,)
    ):
        trips.append(out(trip, packing=outs(i for i in items if i.event_id == trip.id)))
    monday = today - timedelta(days=today.weekday())
    week = days(monday, 7)
    tasks = await owned(db, Task, uid, Task.date >= week[0], Task.date <= week[-1])
    return {
        "today": today.isoformat(),
        "goals": goals,
        "jars": [{"id": j.id, "name": j.name} for j in jars.values()],
        "habits": [{"id": h.id, "name": h.name} for h in habits],
        "trips": trips,
        "week": [d.isoformat() for d in week],
        "tasks": [out(t, done=t.completed_at is not None) for t in tasks],
    }

from datetime import date, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Bill, Block, Event, Goal, Milestone, Person, Task, User
from app.services.pages.common import days, next_yearly, out, outs, owned, today_of


async def _birthdays(
    db: AsyncSession, user_id: int, start: date, end: date
) -> list[dict[str, Any]]:
    found = []
    # A birthday already entered as an event is not listed a second time.
    entered = [
        (e.date, e.title.casefold())
        for e in await owned(db, Event, user_id, Event.kind == "birthday", Event.date >= start)
    ]
    for person in await owned(db, Person, user_id, Person.birthday.is_not(None)):
        assert person.birthday
        coming = next_yearly(person.birthday, start)
        listed = any(d == coming and person.name.casefold() in t for d, t in entered)
        if coming <= end and not listed:
            found.append({"person_id": person.id, "name": person.name, "date": coming.isoformat()})
    return sorted(found, key=lambda b: b["date"])


async def page(db: AsyncSession, user: User, start: date, end: date) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    end = min(end, start + timedelta(days=62))
    events = await owned(
        db,
        Event,
        uid,
        Event.date >= start,
        Event.date <= end,
        order=(Event.date, Event.start, Event.id),
    )
    blocks = await owned(
        db, Block, uid, Block.date >= start, Block.date <= end, order=(Block.date, Block.start)
    )
    tasks = await owned(db, Task, uid, Task.date >= start, Task.date <= end)
    bills = await owned(db, Bill, uid, Bill.due_date >= start, Bill.due_date <= end)
    soon = today + timedelta(days=30)
    upcoming = [
        {"date": e.date.isoformat(), "title": e.title, "kind": "event"}
        for e in await owned(db, Event, uid, Event.date >= today, Event.date <= soon)
    ]
    upcoming += [
        {"date": b.due_date.isoformat(), "title": b.name, "kind": "bill"}
        for b in await owned(
            db, Bill, uid, Bill.paid_at.is_(None), Bill.due_date >= today, Bill.due_date <= soon
        )
    ]
    upcoming += [
        {"date": b["date"], "title": b["name"], "kind": "birthday"}
        for b in await _birthdays(db, uid, today, soon)
    ]
    next_steps = []
    for goal in await owned(db, Goal, uid, Goal.completed_on.is_(None)):
        steps = await owned(
            db,
            Milestone,
            uid,
            Milestone.goal_id == goal.id,
            Milestone.done.is_(False),
            order=(Milestone.position,),
        )
        if steps:
            next_steps.append({"goal": goal.name, "title": steps[0].title})
    return {
        "today": today.isoformat(),
        "days": [d.isoformat() for d in days(start, (end - start).days + 1)],
        "events": outs(events),
        "blocks": outs(blocks),
        "tasks": [out(t, done=t.completed_at is not None) for t in tasks],
        "bills": outs(bills),
        "birthdays": await _birthdays(db, uid, start, end),
        "upcoming": sorted(upcoming, key=lambda u: u["date"]),
        "next_steps": next_steps,
    }

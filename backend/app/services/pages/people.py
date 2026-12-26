from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Chore, ChoreLog, ListItem, Person, Plant, User
from app.services.pages.common import next_yearly, out, outs, owned, today_of


def plant_out(plant: Plant, today: Any) -> dict[str, Any]:
    since = (today - plant.last_watered).days if plant.last_watered else plant.every_days
    growth = None
    if plant.planted_on and plant.harvest_days:
        growth = min(round((today - plant.planted_on).days * 100 / plant.harvest_days), 100)
    return out(plant, days_since=since, thirsty=since >= plant.every_days, growth=growth)


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    items = await owned(db, ListItem, uid, ListItem.list_name.in_(("chores", "groceries", "gift")))
    people = []
    for person in await owned(db, Person, uid):
        since = (today - person.last_called).days if person.last_called else None
        coming = next_yearly(person.birthday, today) if person.birthday else None
        people.append(
            out(
                person,
                birthday_in=(coming - today).days if coming else None,
                days_since_call=since,
                call_due=bool(
                    person.call_every_days and (since is None or since >= person.call_every_days)
                ),
                gifts=outs(i for i in items if i.list_name == "gift" and i.person_id == person.id),
            )
        )
    logs = await owned(db, ChoreLog, uid, ChoreLog.date >= today - timedelta(days=6))
    plants = await owned(db, Plant, uid, Plant.kind == "house")
    return {
        "today": today.isoformat(),
        "people": people,
        "chores": outs(await owned(db, Chore, uid)),
        "jobs_this_week": {p["id"]: sum(x.person_id == p["id"] for x in logs) for p in people},
        "lists": {
            name: outs(i for i in items if i.list_name == name) for name in ("chores", "groceries")
        },
        "plants": [plant_out(p, today) for p in plants],
    }

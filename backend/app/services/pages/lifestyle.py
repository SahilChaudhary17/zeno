from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import auth_queries
from app.orm.models import Card, Event, ListItem, Plant, Practice, Pref, Stop, Subject, User
from app.services.pages.common import out, outs, owned, today_of
from app.services.pages.people import plant_out
from app.services.tools.handlers.lifestyle import DEFAULT_WEEK, route_km, shortest

DEFAULT_FLOW = ["mountain", "cat_cow", "down_dog", "low_lunge", "warrior", "child"]


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    prefs = {p.key: p.value_json for p in await owned(db, Pref, uid)}
    practices = await owned(db, Practice, uid, Practice.date >= today - timedelta(days=27))
    items = await owned(
        db, ListItem, uid, ListItem.list_name.in_(("homework", "packing", "booking"))
    )
    cards = await owned(
        db, Card, uid, Card.deck.in_(("study", "phrase")), order=(Card.level, Card.id)
    )
    subjects = []
    for subject in await owned(db, Subject, uid, order=(Subject.exam_date, Subject.id)):
        mine = [c for c in cards if c.subject_id == subject.id]
        subjects.append(
            out(
                subject,
                days_left=(subject.exam_date - today).days if subject.exam_date else None,
                readiness=round(sum(c.level for c in mine) * 100 / (3 * len(mine))) if mine else 0,
                cards=outs(mine),
            )
        )
    stops = await owned(db, Stop, uid, order=(Stop.day_no, Stop.position, Stop.id))
    trips = []
    for trip in await owned(
        db,
        Event,
        uid,
        Event.kind == "trip",
        Event.date >= today - timedelta(days=14),
        order=(Event.date,),
    ):
        visits = [s for s in stops if s.event_id == trip.id]
        routes = {}
        for day_no in sorted({s.day_no for s in visits}):
            route = [s for s in visits if s.day_no == day_no]
            km = route_km(route)
            saving = km - route_km(shortest(route))
            routes[day_no] = {"km": round(km, 1), "save_km": round(saving, 1)}
        packing = [i for i in items if i.list_name == "packing" and i.event_id == trip.id]
        bookings = [i for i in items if i.list_name == "booking" and i.event_id == trip.id]
        trips.append(
            out(
                trip,
                stops=outs(visits),
                routes=routes,
                packing=outs(packing),
                bookings=outs(bookings),
            )
        )
    beds = await owned(db, Plant, uid, Plant.kind == "bed", order=(Plant.bed_no,))
    return {
        "today": today.isoformat(),
        "currency": user.currency,
        "choice": targets.get("lifestyle") or "yoga",
        "flow": prefs.get("yoga", {}).get("poses") or DEFAULT_FLOW,
        "athlete": {"distance": "5k", "minutes": 30, "week": DEFAULT_WEEK}
        | prefs.get("athlete", {}),
        "practices": [
            {"date": p.date.isoformat(), "kind": p.kind, "minutes": p.minutes} for p in practices
        ],
        "beds": [plant_out(p, today) for p in beds],
        "subjects": subjects,
        "homework": outs(i for i in items if i.list_name == "homework"),
        "trips": trips,
        "phrases": outs(c for c in cards if c.deck == "phrase"),
    }

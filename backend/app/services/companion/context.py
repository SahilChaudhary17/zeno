"""The snapshot the model sees: today and tomorrow, with handles instead of ids."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import day_queries as queries
from app.orm.models import (
    Bill,
    Block,
    Book,
    Chore,
    Event,
    Expense,
    Goal,
    Habit,
    Jar,
    ListItem,
    Meal,
    Milestone,
    Person,
    Plant,
    Reminder,
    Subject,
    Task,
    User,
    WorkoutSet,
)
from app.services.day import service as day_service
from app.services.pages.common import owned
from app.services.tools.refs import RefMap


async def build(db: AsyncSession, user: User) -> tuple[dict[str, Any], RefMap]:
    now = datetime.now(ZoneInfo(user.timezone))
    today = now.date()
    tomorrow = today + timedelta(days=1)
    day = await day_service.snapshot(db, user, today)
    next_day = await day_service.snapshot(db, user, tomorrow)
    spent = await queries.expenses(db, user.id, today)
    refs = RefMap()

    blocks = [
        {
            "ref": refs.add(Block, b.id),
            "title": b.title,
            "date": b.date.isoformat(),
            "start": b.start.strftime("%H:%M"),
            "end": b.end.strftime("%H:%M"),
        }
        for b in [*day.blocks, *day.tomorrow]
    ]
    tasks = [
        {
            "ref": refs.add(Task, t.id),
            "title": t.title,
            "date": t.date.isoformat(),
            "done": t.done,
            "top_three": t.top_three,
        }
        for t in [*day.overdue_tasks, *day.tasks, *next_day.tasks]
    ]
    book = day.book
    snapshot: dict[str, Any] = {
        "name": user.nickname or user.display_name,
        "today": today.isoformat(),
        "weekday": today.strftime("%A"),
        "now": now.strftime("%H:%M"),
        "currency": user.currency,
        "blocks": blocks,
        "tasks": tasks,
        "habits": [
            {"ref": refs.add(Habit, h.id), "name": h.name, "done_today": today in h.done_dates}
            for h in day.habits
        ],
        "book": book
        and {
            "ref": refs.add(Book, book.id),
            "title": book.title,
            "page": book.current_page,
            "pages": book.total_pages,
        },
        "bills": [
            {
                "ref": refs.add(Bill, b.id),
                "name": b.name,
                "amount_minor": b.amount_minor,
                "due": b.due_date.isoformat(),
            }
            for b in day.bills[:10]
        ],
        "events": [
            {"ref": refs.add(Event, e.id), "title": e.title, "date": e.date.isoformat()}
            for e in day.events[:10]
        ],
        "expenses_today": [
            {"ref": refs.add(Expense, x.id), "label": x.label, "amount_minor": x.amount_minor}
            for x in spent
        ],
        "water_glasses": day.water.model_dump(),
        "steps": day.steps.model_dump(),
        "money": day.money.model_dump(),
    }
    zone = ZoneInfo(user.timezone)
    upcoming = await owned(db, Reminder, user.id, Reminder.fired_at.is_(None), order=(Reminder.at,))
    snapshot["reminders"] = [
        {
            "ref": refs.add(Reminder, r.id),
            "text": r.text,
            "at": r.at.replace(tzinfo=UTC).astimezone(zone).strftime("%Y-%m-%d %H:%M"),
        }
        for r in upcoming[:15]
    ]
    snapshot |= await _planner(db, user, today, refs)
    return snapshot, refs


async def _planner(db: AsyncSession, user: User, today: date, refs: RefMap) -> dict[str, Any]:
    """The planner pages, briefly: enough for the model to name what it means."""
    uid = user.id

    async def some(model: Any, *where: Any, limit: int = 15) -> list[Any]:
        rows = await owned(db, model, uid, *where, order=(model.id.desc(),))
        return rows[:limit]

    goals = []
    for goal in await some(Goal, limit=8):
        steps = await some(Milestone, Milestone.goal_id == goal.id, Milestone.done.is_(False))
        goals.append(
            {
                "ref": refs.add(Goal, goal.id),
                "name": goal.name,
                "open_steps": [
                    {"ref": refs.add(Milestone, s.id), "title": s.title} for s in steps[::-1][:5]
                ],
            }
        )
    return {
        "goals": goals,
        "jars": [{"ref": refs.add(Jar, j.id), "name": j.name} for j in await some(Jar)],
        "list_items": [
            {"ref": refs.add(ListItem, i.id), "list": i.list_name, "text": i.text}
            for i in await some(ListItem, ListItem.done.is_(False), limit=30)
        ],
        "people": [{"ref": refs.add(Person, p.id), "name": p.name} for p in await some(Person)],
        "chores": [{"ref": refs.add(Chore, c.id), "title": c.title} for c in await some(Chore)],
        "plants": [{"ref": refs.add(Plant, p.id), "name": p.name} for p in await some(Plant)],
        "books": [
            {"ref": refs.add(Book, b.id), "title": b.title, "status": b.status}
            for b in await some(Book)
        ],
        "trips": [
            {"ref": refs.add(Event, e.id), "title": e.title, "date": e.date.isoformat()}
            for e in await some(Event, Event.kind == "trip", Event.date >= today)
        ],
        "subjects": [{"ref": refs.add(Subject, s.id), "name": s.name} for s in await some(Subject)],
        "meals": [
            {"ref": refs.add(Meal, m.id), "title": m.title, "date": m.date.isoformat()}
            for m in await some(Meal, Meal.date >= today)
        ],
        "workout_today": [
            {"ref": refs.add(WorkoutSet, w.id), "exercise": w.exercise, "done": w.done}
            for w in await some(WorkoutSet, WorkoutSet.date == today, limit=30)
        ],
    }

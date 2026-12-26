from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.onboarding import DEFAULT_STEPS, DEFAULT_WATER_GLASSES
from app.orm import auth_queries
from app.orm.models import (
    FoodPortion,
    Meal,
    SleepLog,
    StepsEntry,
    User,
    WaterLog,
    WorkoutSet,
)
from app.services.pages.common import days, out, outs, owned, today_of


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    week = days(today - timedelta(days=6), 7)
    monday = today - timedelta(days=today.weekday())
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    water = await owned(db, WaterLog, uid, WaterLog.date >= week[0])
    steps = {r.date: r.count for r in await owned(db, StepsEntry, uid, StepsEntry.date >= week[0])}
    sleep = await owned(db, SleepLog, uid, SleepLog.date >= week[0], order=(SleepLog.date,))
    sets = await owned(db, WorkoutSet, uid, WorkoutSet.date >= min(monday, week[0]))
    food = await owned(db, FoodPortion, uid, FoodPortion.date == today)
    meals = await owned(
        db,
        Meal,
        uid,
        Meal.date >= monday,
        Meal.date < monday + timedelta(days=14),
        order=(Meal.date, Meal.id),
    )
    muscles: dict[str, int] = {}
    for s in sets:
        if s.done and s.date >= monday:
            muscles[s.muscle] = muscles.get(s.muscle, 0) + 1
    return {
        "today": today.isoformat(),
        "water": {
            "value": sum(w.glasses for w in water if w.date == today),
            "target": targets.get("water_glasses") or DEFAULT_WATER_GLASSES,
        },
        "steps": {"value": steps.get(today, 0), "target": targets.get("steps", DEFAULT_STEPS)},
        "history": [
            {
                "date": d.isoformat(),
                "water": sum(w.glasses for w in water if w.date == d),
                "steps": steps.get(d, 0),
            }
            for d in week
        ],
        "sleep": outs(sleep),
        "sets": [out(s) for s in sets if s.date == today],
        "muscles": muscles,
        "food": {
            group: sum(1 for f in food if f.food_group == group)
            for group in ("vegetables", "fruit", "grains", "protein", "dairy")
        },
        "meals": outs(meals),
        "monday": monday.isoformat(),
    }

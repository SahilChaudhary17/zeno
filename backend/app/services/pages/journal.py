from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Day, FocusSession, Gratitude, JournalEntry, User
from app.services.pages.common import outs, owned, today_of


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    year = today - timedelta(days=364)
    entries = await owned(
        db, JournalEntry, uid, JournalEntry.date >= year, order=(JournalEntry.date.desc(),)
    )
    gratitude = await owned(db, Gratitude, uid, Gratitude.date >= today - timedelta(days=13))
    moods = await owned(db, Day, uid, Day.date >= year, order=(Day.date,))
    focus = await owned(
        db,
        FocusSession,
        uid,
        FocusSession.date >= today - timedelta(days=29),
        order=(FocusSession.date, FocusSession.id),
    )
    return {
        "today": today.isoformat(),
        "entries": outs(entries),
        "gratitude": outs(gratitude),
        "moods": [{"date": d.date.isoformat(), "mood": d.mood} for d in moods if d.mood],
        "flowers": [{"date": f.date.isoformat(), "minutes": f.minutes} for f in focus],
    }

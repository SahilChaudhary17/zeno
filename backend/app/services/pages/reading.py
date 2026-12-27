from datetime import timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import auth_queries
from app.orm.models import Book, Card, ReadingLog, User
from app.services.pages.common import days, outs, owned, today_of


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    books = await owned(db, Book, uid, order=(Book.queue_position, Book.id))
    start = today - timedelta(days=today.weekday() + 77)  # twelve whole weeks
    logs = await owned(db, ReadingLog, uid, ReadingLog.date >= start)
    pages: dict[str, int] = {}
    for log in logs:
        pages[log.date.isoformat()] = pages.get(log.date.isoformat(), 0) + log.pages
    cards = await owned(db, Card, uid, Card.deck == "language", order=(Card.level, Card.id))
    return {
        "today": today.isoformat(),
        "books": outs(books),
        "yearly_goal": targets.get("books_per_year"),
        "finished_this_year": sum(
            1 for b in books if b.finished_on and b.finished_on.year == today.year
        ),
        "heat": [
            {"date": d.isoformat(), "pages": pages.get(d.isoformat(), 0)}
            for d in days(start, (today - start).days + 1)
        ],
        "cards": outs(cards),
        "xp": sum(c.xp for c in cards),
    }

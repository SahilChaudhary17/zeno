"""Sarvam sorts newly imported events into Zeno's categories, from their titles alone.

Best effort: a failed call leaves the events uncategorised and the sync goes on. Only new
events are sorted, so a category the user picked is never replaced, and an event isn't sent
twice.
"""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm.models import Event
from app.services.sarvam import client as sarvam
from app.services.sarvam import usage

log = logging.getLogger("zeno.google")

MAX_TITLES = 100  # different titles in one request; recurring events share theirs


async def categorise(db: AsyncSession, user_id: int, events: list[Event]) -> None:
    """Give each uncategorised event the category its title suggests. The caller commits."""
    waiting = [e for e in events if e.category is None]
    titles = list(dict.fromkeys(e.title for e in waiting))[:MAX_TITLES]
    if not titles:
        return
    try:
        with usage.counted(db, user_id):
            picked = dict(zip(titles, await sarvam.categorise(titles), strict=True))
    except sarvam.SarvamError:
        log.info("imported events left uncategorised")
        return
    for event in waiting:
        event.category = picked.get(event.title)

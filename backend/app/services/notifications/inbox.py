"""The user's notification inbox. `engine` decides what goes into it."""

from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.notifications import NotificationList, NotificationOut
from app.orm import auth_queries
from app.orm.models import Notification, User
from app.services.notifications import engine
from app.services.tools.context import now_utc

SHOWN = 30


def _utc(moment: datetime) -> str:
    return f"{moment.isoformat(timespec='seconds')}Z"


async def listing(db: AsyncSession, user: User) -> NotificationList:
    """Also records what has come due, and says when to ask next."""
    user_id = user.id
    next_at = await engine.refresh(db, user)
    mine = Notification.user_id == user_id
    rows = await db.scalars(
        select(Notification)
        .where(mine)
        .order_by(Notification.due_at.desc(), Notification.id.desc())
        .limit(SHOWN)
    )
    unread = await db.scalar(select(func.count()).where(mine, Notification.read_at.is_(None)))
    return NotificationList(
        items=[
            NotificationOut.model_validate(
                {
                    "id": n.id,
                    "kind": n.kind,
                    "title": n.title,
                    "body": n.body,
                    "link": n.link,
                    "due_at": _utc(n.due_at),
                    "read": n.read_at is not None,
                }
            )
            for n in rows
        ],
        unread=unread or 0,
        next_at=next_at and _utc(next_at),
        prefs=engine.enabled(await auth_queries.get_settings_row(db, user_id)),
    )


async def mark_read(db: AsyncSession, user_id: int, notification_id: int | None = None) -> None:
    """One notification, or with no id all of them."""
    query = update(Notification).where(
        Notification.user_id == user_id, Notification.read_at.is_(None)
    )
    if notification_id is not None:
        query = query.where(Notification.id == notification_id)
    await db.execute(query.values(read_at=now_utc()))
    await db.commit()

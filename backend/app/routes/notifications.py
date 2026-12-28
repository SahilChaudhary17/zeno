from typing import Annotated

from fastapi import APIRouter, Path, status
from sqlalchemy import func, select, update

from app.custom_types.notifications import NotificationList, NotificationOut
from app.middlewares.auth import CurrentUser, DbSession
from app.orm import auth_queries
from app.orm.models import Notification
from app.services.notifications import engine
from app.services.tools.context import now_utc

router = APIRouter(prefix="/notifications")

SHOWN = 30


def _utc(value: str) -> str:
    return f"{value}Z"


@router.get("")
async def notifications(db: DbSession, user: CurrentUser) -> NotificationList:
    """The inbox. Asking also records what has come due, and says when to ask next."""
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
                    "due_at": _utc(n.due_at.isoformat(timespec="seconds")),
                    "read": n.read_at is not None,
                }
            )
            for n in rows
        ],
        unread=unread or 0,
        next_at=next_at and _utc(next_at.isoformat(timespec="seconds")),
        prefs=engine.enabled(await auth_queries.get_settings_row(db, user_id)),
    )


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def read_all(db: DbSession, user: CurrentUser) -> None:
    await db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.read_at.is_(None))
        .values(read_at=now_utc())
    )
    await db.commit()


@router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def read(
    notification_id: Annotated[int, Path(ge=1, le=2**62)], db: DbSession, user: CurrentUser
) -> None:
    await db.execute(
        update(Notification)
        .where(
            Notification.id == notification_id,
            Notification.user_id == user.id,
            Notification.read_at.is_(None),
        )
        .values(read_at=now_utc())
    )
    await db.commit()

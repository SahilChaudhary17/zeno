from typing import Annotated

from fastapi import APIRouter, Path, status

from app.custom_types.notifications import NotificationList
from app.middlewares.auth import CurrentUser, DbSession
from app.services.notifications import inbox

router = APIRouter(prefix="/notifications")


@router.get("")
async def notifications(db: DbSession, user: CurrentUser) -> NotificationList:
    return await inbox.listing(db, user)


@router.post("/read-all", status_code=status.HTTP_204_NO_CONTENT)
async def read_all(db: DbSession, user: CurrentUser) -> None:
    await inbox.mark_read(db, user.id)


@router.post("/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
async def read(
    notification_id: Annotated[int, Path(ge=1, le=2**62)], db: DbSession, user: CurrentUser
) -> None:
    await inbox.mark_read(db, user.id, notification_id)

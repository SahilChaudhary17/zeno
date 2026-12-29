"""Scheduled jobs for hosts without a long-running process (vercel.json `crons`)."""

from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Header, status

from app.configs.settings import get_settings
from app.errors.exceptions import NotAuthenticatedError
from app.middlewares.auth import DbSession
from app.services.google_calendar.sync import sync_due
from app.services.privacy.purge import purge_deleted_accounts

router = APIRouter(prefix="/cron")
Authorization = Annotated[str, Header()]


def _check(authorization: str) -> None:
    secret = get_settings().cron_secret
    if not secret or not compare_digest(authorization.encode(), f"Bearer {secret}".encode()):
        raise NotAuthenticatedError


@router.get("/purge", status_code=status.HTTP_204_NO_CONTENT)
async def purge(db: DbSession, authorization: Authorization = "") -> None:
    _check(authorization)
    await purge_deleted_accounts(db)


@router.get("/google-sync", status_code=status.HTTP_204_NO_CONTENT)
async def google_sync(db: DbSession, authorization: Authorization = "") -> None:
    """Imports for people who haven't opened Zeno lately: twice a day at most each."""
    _check(authorization)
    await sync_due(db)

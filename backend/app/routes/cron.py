"""Scheduled jobs for hosts without a long-running process (vercel.json `crons`)."""

from secrets import compare_digest
from typing import Annotated

from fastapi import APIRouter, Header, status

from app.configs.settings import get_settings
from app.errors.exceptions import NotAuthenticatedError
from app.middlewares.auth import DbSession
from app.services.demo import service as demo
from app.services.privacy.purge import purge_deleted_accounts

router = APIRouter(prefix="/cron")


@router.get("/purge", status_code=status.HTTP_204_NO_CONTENT)
async def purge(db: DbSession, authorization: Annotated[str, Header()] = "") -> None:
    secret = get_settings().cron_secret
    if not secret or not compare_digest(authorization.encode(), f"Bearer {secret}".encode()):
        raise NotAuthenticatedError
    await purge_deleted_accounts(db)
    await demo.prepare(db)  # a fresh demo account for the new day

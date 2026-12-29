"""Read-only admin reports (§9). Each request is checked, audited and run with the database
role that can read the admin views and nothing else."""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.errors.exceptions import AdminOnlyError
from app.middlewares.auth import CurrentUser, DbSession
from app.orm.admin_views import ROLE
from app.orm.models import AdminAuditLog
from app.services.admin import service

router = APIRouter(prefix="/admin")


async def admin_db(
    request: Request, db: DbSession, user: CurrentUser
) -> AsyncIterator[AsyncSession]:
    if user.role != "admin":
        raise AdminOnlyError
    db.add(AdminAuditLog(admin_id=user.id, path=request.url.path[:80]))
    await db.commit()
    if db.get_bind().dialect.name == "postgresql":
        # Lasts for this transaction. If the role is missing, the request fails.
        await db.execute(text(f"SET LOCAL ROLE {ROLE}"))
    try:
        yield db
    finally:
        await db.rollback()


AdminDb = Annotated[AsyncSession, Depends(admin_db)]
Days = Annotated[int, Query(ge=1, le=90)]


@router.get("/overview")
async def overview(db: AdminDb, days: Days = 30) -> service.Report:
    return await service.overview(db, days)


@router.get("/acquisition")
async def acquisition(db: AdminDb, days: Days = 30) -> service.Report:
    return await service.acquisition(db, days)


@router.get("/product")
async def product(db: AdminDb, days: Days = 30) -> service.Report:
    return await service.product(db, days)


@router.get("/companion")
async def companion(db: AdminDb, days: Days = 30) -> service.Report:
    return await service.companion(db, days)


@router.get("/health")
async def health(db: AdminDb, days: Days = 30) -> service.Report:
    return await service.health(db, days)

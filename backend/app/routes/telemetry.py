from fastapi import APIRouter, Request, status

from app.custom_types.telemetry import ErrorReport, EventBatch, TouchIn
from app.middlewares.auth import CurrentUser, DbSession
from app.services.telemetry import service

router = APIRouter(prefix="/telemetry")
_NONE = status.HTTP_204_NO_CONTENT


@router.post("/visit", status_code=_NONE)
async def visit(data: TouchIn, request: Request, db: DbSession) -> None:
    """Public: a signed-out visitor arriving."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    ip = forwarded or (request.client.host if request.client else "")
    await service.record_visit(db, data, ip, request.headers.get("user-agent", ""))


@router.post("/batch", status_code=_NONE)
async def batch(data: EventBatch, db: DbSession, user: CurrentUser) -> None:
    await service.record_batch(db, user, data)


@router.post("/error", status_code=_NONE)
async def error(data: ErrorReport, db: DbSession) -> None:
    await service.record_error(db, data)

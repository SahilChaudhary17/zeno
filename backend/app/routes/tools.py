from typing import Annotated

from fastapi import APIRouter, Query

from app.custom_types.tools import (
    ActivityItem,
    CompanionResponse,
    ToolInfo,
    ToolRequest,
    UndoRequest,
)
from app.errors.exceptions import UndoBlockedError
from app.middlewares.auth import CurrentUser, DbSession
from app.services.tools import executor

router = APIRouter()


@router.get("/tools")
async def list_tools(_: CurrentUser) -> list[ToolInfo]:
    return executor.tool_infos()


@router.post("/tools/execute")
async def execute_tool(data: ToolRequest, db: DbSession, user: CurrentUser) -> CompanionResponse:
    """The one write path for UI buttons (source = ui)."""
    return await executor.execute(
        db, user, request_id=data.request_id, calls=[(data.tool, data.args)], source="ui"
    )


@router.post("/companion/undo")
async def undo(data: UndoRequest, db: DbSession, user: CurrentUser) -> CompanionResponse:
    try:
        return await executor.undo_executions(
            db,
            user,
            request_id=data.request_id,
            batch_id=data.batch_id,
            execution_ids=data.execution_ids,
        )
    except executor.UndoRejectedError as error:
        raise UndoBlockedError(error.message) from error


@router.get("/activity")
async def activity(
    db: DbSession, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=100)] = 50
) -> list[ActivityItem]:
    rows = await executor.activity(db, user, limit)
    return [
        ActivityItem(
            execution_id=str(r.id),
            batch_id=r.batch_id,
            tool=r.tool,
            summary=r.summary or r.tool,
            status=r.status,
            source=r.source,
            created_at=r.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        for r in rows
    ]

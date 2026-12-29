from typing import Literal

from app.custom_types.tools import HandlerResult, ToolArgs, text
from app.orm.models import Feedback
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create


class ReportArgs(ToolArgs):
    message: text(500)  # type: ignore[valid-type]
    kind: Literal["bug", "idea"] = "bug"


async def report_send(ctx: ToolContext, args: ReportArgs) -> HandlerResult:
    row = Feedback(user_id=ctx.uid, kind=args.kind, message=args.message)
    return await create(ctx, row, "feedback", {})

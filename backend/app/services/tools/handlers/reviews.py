from datetime import date as Date
from typing import Annotated

from pydantic import Field
from sqlalchemy import select

from app.custom_types.tools import HandlerResult, Rejection, ToolArgs, text
from app.orm.models import Review
from app.services.pages.review import week_stats
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, update, week_start


class ReviewSaveArgs(ToolArgs):
    week_start: Date
    went_well: text(500) | None = None  # type: ignore[valid-type]
    change_next: text(500) | None = None  # type: ignore[valid-type]
    highlights: Annotated[list[text(200)], Field(max_length=5)] = []  # type: ignore[valid-type]


async def review_save(ctx: ToolContext, args: ReviewSaveArgs) -> HandlerResult:
    monday = week_start(args.week_start)
    if monday != args.week_start or not 0 <= (week_start(ctx.today) - monday).days <= 7:
        raise Rejection("rule_violation:wrong_week", "You can review this week or last week")
    values = {
        "went_well": args.went_well,
        "change_next": args.change_next,
        "highlights_json": list(args.highlights),
        "stats_json": await week_stats(ctx.db, ctx.uid, ctx.user.currency, monday),
    }
    row = await ctx.db.scalar(
        select(Review).where(Review.user_id == ctx.uid, Review.week_start == monday)
    )
    summary = {"week": monday.isoformat()}
    if row is None:
        row = Review(user_id=ctx.uid, week_start=monday, **values)
        return await create(ctx, row, "reviews", summary, reused=True)
    return await update(ctx, row, "reviews", summary, **values)

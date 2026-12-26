from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field

from app.custom_types.tools import HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Bill, Expense, utcnow
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete

Category = Literal["food", "transport", "shopping", "bills", "health", "entertainment", "other"]
Amount = Annotated[int, Field(ge=1, le=10_000_000)]


def money(minor: int, currency: str) -> str:
    return f"{minor / 100:,.2f} {currency}"


class ExpenseAddArgs(ToolArgs):
    amount_minor: Amount
    label: text(60)  # type: ignore[valid-type]
    category: Category
    date: Date
    currency: Annotated[str, Field(min_length=3, max_length=3)] | None = None


class ExpenseDeleteArgs(ToolArgs):
    expense_ref: Ref


class BillCreateArgs(ToolArgs):
    name: text(60)  # type: ignore[valid-type]
    amount_minor: Amount
    due_date: Date


class BillRefArgs(ToolArgs):
    bill_ref: Ref


async def expense_add(ctx: ToolContext, args: ExpenseAddArgs) -> HandlerResult:
    currency = ctx.check_currency(args.currency)
    ctx.check_date(args.date)
    row = Expense(
        user_id=ctx.uid,
        date=args.date,
        amount_minor=args.amount_minor,
        currency=currency,
        label=args.label,
        category=args.category,
    )
    summary = {"amount": money(args.amount_minor, currency), "label": args.label}
    return await create(ctx, row, "expenses", summary)


async def expense_delete(ctx: ToolContext, args: ExpenseDeleteArgs) -> HandlerResult:
    row = await ctx.owned(Expense, args.expense_ref)
    return await soft_delete(ctx, row, "expenses", {"label": row.label})


async def bill_create(ctx: ToolContext, args: BillCreateArgs) -> HandlerResult:
    row = Bill(
        user_id=ctx.uid,
        name=args.name,
        amount_minor=args.amount_minor,
        currency=ctx.user.currency,
        due_date=args.due_date,
    )
    return await create(
        ctx, row, "bills", {"name": args.name, "due_date": args.due_date.isoformat()}
    )


async def bill_mark_paid(ctx: ToolContext, args: BillRefArgs) -> HandlerResult:
    row = await ctx.owned(Bill, args.bill_ref, soft_delete=False)
    if row.paid_at is not None:
        raise Rejection("rule_violation:already_paid", "That bill is already paid")
    row.paid_at = ctx.now
    await ctx.db.flush()
    inverse = [undo.update_op("bills", row.id, {"paid_at": None}, {"paid_at": ctx.now})]
    return HandlerResult({"name": row.name}, inverse)


__all__ = ["utcnow"]

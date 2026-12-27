from calendar import monthrange
from datetime import date as Date
from typing import Annotated, Literal

from pydantic import Field

from app.custom_types.tools import MAX_MONEY, HandlerResult, Ref, Rejection, ToolArgs, text
from app.orm.models import Bill, Expense, Jar, utcnow
from app.services.tools import undo
from app.services.tools.context import ToolContext
from app.services.tools.handlers._common import create, soft_delete, update

Category = Literal["food", "transport", "shopping", "bills", "health", "entertainment", "other"]
Amount = Annotated[int, Field(ge=1, le=MAX_MONEY)]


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


class ExpenseUpdateArgs(ToolArgs):
    expense_ref: Ref
    amount_minor: Amount | None = None
    label: text(60) | None = None  # type: ignore[valid-type]
    category: Category | None = None


class BillCreateArgs(ToolArgs):
    name: text(60)  # type: ignore[valid-type]
    amount_minor: Amount
    due_date: Date
    repeats_monthly: bool = False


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


async def expense_update(ctx: ToolContext, args: ExpenseUpdateArgs) -> HandlerResult:
    row = await ctx.owned(Expense, args.expense_ref)
    wanted = args.model_dump(exclude={"expense_ref"}, exclude_none=True)
    changes = {k: v for k, v in wanted.items() if getattr(row, k) != v}
    if not changes:
        raise Rejection("rule_violation:no_change", "That expense is already like that")
    amount = changes.get("amount_minor", row.amount_minor)
    summary = {"label": changes.get("label", row.label), "amount": money(amount, row.currency)}
    return await update(ctx, row, "expenses", summary, **changes)


async def bill_create(ctx: ToolContext, args: BillCreateArgs) -> HandlerResult:
    row = Bill(
        user_id=ctx.uid,
        name=args.name,
        amount_minor=args.amount_minor,
        currency=ctx.user.currency,
        due_date=args.due_date,
        repeats_monthly=args.repeats_monthly,
    )
    return await create(
        ctx, row, "bills", {"name": args.name, "due_date": args.due_date.isoformat()}
    )


async def bill_mark_paid(ctx: ToolContext, args: BillRefArgs) -> HandlerResult:
    row = await ctx.owned(Bill, args.bill_ref)
    if row.paid_at is not None:
        raise Rejection("rule_violation:already_paid", "That bill is already paid")
    row.paid_at = ctx.now
    await ctx.db.flush()
    inverse = [undo.update_op("bills", row.id, {"paid_at": None}, {"paid_at": ctx.now})]
    if row.repeats_monthly:  # schedule next month's
        year, month = divmod(row.due_date.month, 12)
        year, month = row.due_date.year + year, month + 1
        due = Date(year, month, min(row.due_date.day, monthrange(year, month)[1]))
        upcoming = Bill(
            user_id=ctx.uid,
            name=row.name,
            amount_minor=row.amount_minor,
            currency=row.currency,
            due_date=due,
            repeats_monthly=True,
        )
        inverse += (await create(ctx, upcoming, "bills", {})).inverse
    return HandlerResult({"name": row.name}, inverse)


class JarCreateArgs(ToolArgs):
    name: text(60)  # type: ignore[valid-type]
    target_minor: Amount
    monthly_minor: Amount | None = None


class JarDepositArgs(ToolArgs):
    jar_ref: Ref
    amount_minor: Amount


class JarRefArgs(ToolArgs):
    jar_ref: Ref


async def bill_delete(ctx: ToolContext, args: BillRefArgs) -> HandlerResult:
    row = await ctx.owned(Bill, args.bill_ref)
    return await soft_delete(ctx, row, "bills", {"name": row.name})


async def jar_create(ctx: ToolContext, args: JarCreateArgs) -> HandlerResult:
    row = Jar(
        user_id=ctx.uid,
        name=args.name,
        target_minor=args.target_minor,
        monthly_minor=args.monthly_minor,
        saved_minor=0,
    )
    return await create(ctx, row, "jars", {"name": args.name})


async def jar_deposit(ctx: ToolContext, args: JarDepositArgs) -> HandlerResult:
    row = await ctx.owned(Jar, args.jar_ref)
    total = row.saved_minor + args.amount_minor
    if total > MAX_MONEY:
        raise Rejection("rule_violation:too_much", "That number is too large to store")
    summary = {"amount": money(args.amount_minor, ctx.user.currency), "name": row.name}
    return await update(ctx, row, "jars", summary, saved_minor=total)


async def jar_delete(ctx: ToolContext, args: JarRefArgs) -> HandlerResult:
    row = await ctx.owned(Jar, args.jar_ref)
    return await soft_delete(ctx, row, "jars", {"name": row.name})


__all__ = ["utcnow"]

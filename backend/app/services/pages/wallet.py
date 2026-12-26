from datetime import date, timedelta
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import auth_queries
from app.orm.models import Bill, Expense, Jar, User
from app.services.pages.common import outs, owned, today_of


def month_start(day: date, back: int = 0) -> date:
    year, month = divmod(day.year * 12 + day.month - 1 - back, 12)
    return date(year, month + 1, 1)


async def page(db: AsyncSession, user: User) -> dict[str, Any]:
    uid, today = user.id, today_of(user)
    targets = (await auth_queries.get_settings_row(db, uid)).targets_json
    expenses = await owned(
        db,
        Expense,
        uid,
        Expense.date >= month_start(today, 5),
        Expense.currency == user.currency,
        order=(Expense.date.desc(), Expense.id.desc()),
    )
    this_month = [e for e in expenses if e.date >= month_start(today)]
    categories: dict[str, int] = {}
    for e in this_month:
        categories[e.category] = categories.get(e.category, 0) + e.amount_minor
    months = [month_start(today, back) for back in range(5, -1, -1)]
    bills = await owned(
        db,
        Bill,
        uid,
        (Bill.paid_at.is_(None)) | (Bill.due_date >= month_start(today) - timedelta(days=7)),
        order=(Bill.due_date, Bill.id),
    )
    return {
        "today": today.isoformat(),
        "currency": user.currency,
        "daily_budget_minor": targets.get("daily_budget_minor"),
        "monthly_budget_minor": targets.get("monthly_budget_minor"),
        "month_spent_minor": sum(e.amount_minor for e in this_month),
        "today_spent_minor": sum(e.amount_minor for e in this_month if e.date == today),
        "categories": categories,
        "months": [
            {
                "month": m.isoformat(),
                "spent_minor": sum(e.amount_minor for e in expenses if month_start(e.date) == m),
            }
            for m in months
        ],
        "expenses": outs(this_month[:60]),
        "bills": outs(bills),
        "jars": outs(await owned(db, Jar, uid)),
    }

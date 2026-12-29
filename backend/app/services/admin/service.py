"""Admin reports, built only from the views in `orm/admin_views.py`. Dates are UTC."""

import math
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.orm import admin_views as views
from app.orm.models import utcnow
from app.services.telemetry.service import actor_id

Report = dict[str, Any]


def _since(days: int) -> datetime:
    start = utcnow().date() - timedelta(days=days - 1)
    return datetime.combine(start, datetime.min.time())


def _share(part: int, whole: int) -> float | None:
    """None when there is nobody to measure, so the screen says so instead of showing 0%."""
    return round(100 * part / whole, 1) if whole else None


def _per_day(dates: list[date], days: int) -> list[Report]:
    counts = Counter(dates)
    first = _since(days).date()
    return [
        {"date": str(day), "count": counts[day]}
        for day in (first + timedelta(days=n) for n in range(days))
    ]


async def _people(db: AsyncSession) -> list[Any]:
    return list((await db.execute(select(views.users))).all())


async def _active_days(db: AsyncSession) -> dict[int, set[date]]:
    days: dict[int, set[date]] = defaultdict(set)
    for row in await db.execute(select(views.activity)):
        days[row.user_ref].add(row.date)
    return days


def _retention(people: list[Any], active: dict[int, set[date]], after: int) -> Report:
    """Of accounts old enough, how many did something `after` days from signing up."""
    today = utcnow().date()
    due = [u for u in people if u.created_at.date() + timedelta(days=after) <= today]
    kept = sum(u.created_at.date() + timedelta(days=after) in active[u.user_ref] for u in due)
    return {"eligible": len(due), "retained": kept, "rate": _share(kept, len(due))}


WEEKS = 8


def _cohorts(people: list[Any], active: dict[int, set[date]]) -> list[Report]:
    """By the week they signed up: the share who did something in each week since."""
    today = utcnow().date()
    monday = today - timedelta(days=today.weekday())
    cohorts = []
    for back in range(WEEKS - 1, -1, -1):
        start = monday - timedelta(weeks=back)
        members = [u for u in people if start <= u.created_at.date() < start + timedelta(weeks=1)]
        if not members:
            continue
        weeks = []
        for n in range(back + 1):
            first = start + timedelta(weeks=n)
            last = first + timedelta(weeks=1)
            kept = sum(any(first <= d < last for d in active.get(u.user_ref, ())) for u in members)
            weeks.append(_share(kept, len(members)))
        cohorts.append({"week": str(start), "size": len(members), "weeks": weeks})
    return cohorts


async def overview(db: AsyncSession, days: int) -> Report:
    people, active = await _people(db), await _active_days(db)
    today = utcnow().date()

    def active_within(window: int) -> int:
        first = today - timedelta(days=window - 1)
        return sum(any(d >= first for d in seen) for seen in active.values())

    dau, wau, mau = active_within(1), active_within(7), active_within(30)
    signups = [u.created_at.date() for u in people if u.created_at >= _since(days)]
    return {
        "users": len(people),
        "onboarded": sum(u.onboarded_at is not None for u in people),
        "new_users": len(signups),
        "dau": dau,
        "wau": wau,
        "mau": mau,
        "stickiness": _share(dau, mau),
        "d1": _retention(people, active, 1),
        "d7": _retention(people, active, 7),
        "signups": _per_day(signups, days),
        "active": _per_day(
            [d for seen in active.values() for d in seen if d >= _since(days).date()], days
        ),
        "cohorts": _cohorts(people, active),
        "countries": [
            {"label": k, "count": v} for k, v in Counter(u.country for u in people).most_common(10)
        ],
    }


async def acquisition(db: AsyncSession, days: int) -> Report:
    table = views.acquisition
    rows = (await db.execute(select(table).where(table.c.created_at >= _since(days)))).all()

    def grouped(*names: str) -> list[Report]:
        out: dict[tuple[str, ...], Counter[str]] = defaultdict(Counter)
        for row in rows:
            if row.kind in ("visit", "signup"):
                out[tuple(getattr(row, n) or "" for n in names)][row.kind] += 1
        return sorted(
            (
                {
                    **dict(zip(names, key, strict=True)),
                    "visits": c["visit"],
                    "signups": c["signup"],
                    "conversion": _share(c["signup"], c["visit"]),
                }
                for key, c in out.items()
            ),
            key=lambda r: (-r["visits"], -r["signups"]),
        )

    active = await _active_days(db)
    actors = {actor_id(u.user_ref): u.user_ref for u in await _people(db)}
    attributed: dict[str, dict[str, Counter[str]]] = {
        "first": defaultdict(Counter),
        "last": defaultdict(Counter),
    }
    for row in rows:
        if row.kind in attributed and row.actor_id in actors:
            tally = attributed[row.kind][row.channel]
            tally["accounts"] += 1
            tally["activated"] += bool(active.get(actors[row.actor_id]))
    channels = sorted(set(attributed["first"]) | set(attributed["last"]))
    visits = sum(r.kind == "visit" for r in rows)
    signups = sum(r.kind == "signup" for r in rows)
    return {
        "visits": visits,
        "signups": signups,
        "conversion": _share(signups, visits),
        "visits_per_day": _per_day([r.created_at.date() for r in rows if r.kind == "visit"], days),
        "signups_per_day": _per_day(
            [r.created_at.date() for r in rows if r.kind == "signup"], days
        ),
        "channels": grouped("channel"),
        "campaigns": grouped("source", "medium", "campaign"),
        "touches": [
            {
                "channel": channel,
                "first_accounts": attributed["first"][channel]["accounts"],
                "first_activated": attributed["first"][channel]["activated"],
                "last_accounts": attributed["last"][channel]["accounts"],
                "last_activated": attributed["last"][channel]["activated"],
            }
            for channel in channels
        ],
    }


def _ranked(counts: Counter[str]) -> list[Report]:
    return [{"label": k, "count": v} for k, v in counts.most_common(10)]


async def product(db: AsyncSession, days: int) -> Report:
    since = _since(days)
    people, active = await _people(db), await _active_days(db)
    cohort = [u for u in people if u.created_at >= since]
    funnel = [
        ("Signed up", len(cohort)),
        ("Finished onboarding", sum(u.onboarded_at is not None for u in cohort)),
        ("Did a first action", sum(bool(active.get(u.user_ref)) for u in cohort)),
        ("Came back another day", sum(len(active.get(u.user_ref, ())) > 1 for u in cohort)),
    ]
    events = (
        await db.execute(select(views.telemetry).where(views.telemetry.c.created_at >= since))
    ).all()
    tools: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    pages: Counter[str] = Counter()
    for event in events:
        props = event.props_json or {}
        if event.name == "tools_executed":
            tools.update(props.get("tools", []))
            sources["Companion" if props.get("source") == "llm" else "Buttons"] += props.get(
                "count", 0
            )
        elif event.name == "page_viewed":
            pages[props.get("page", "")] += 1

    return {
        "funnel": [{"label": label, "count": count} for label, count in funnel],
        "consented_accounts": len({e.actor_id for e in events}),
        "tools": _ranked(tools),
        "sources": _ranked(sources),
        "pages": _ranked(pages),
    }


async def companion(db: AsyncSession, days: int) -> Report:
    """How well the companion understood people. Every account, the demo one included."""
    since = _since(days)

    async def said(table: Any) -> list[Any]:
        query = select(table).where(table.c.created_at >= since, table.c.source == "llm")
        return list((await db.execute(query)).all())

    turns, actions = await said(views.turns), await said(views.actions)
    outcomes = Counter(t.outcome for t in turns)
    status = Counter(a.status for a in actions)
    done = status["executed"] + status["undone"]
    return {
        "turns": len(turns),
        "understood": _share(
            outcomes["executed"] + outcomes["answer"] + outcomes["clarify"], len(turns)
        ),
        "actions": done,
        "undo_rate": _share(status["undone"], done),
        "rejected": status["rejected"] + status["failed"],
        "turns_per_day": _per_day([t.created_at.date() for t in turns], days),
        "outcomes": _ranked(outcomes),
        "intents": _ranked(Counter(t.intent for t in turns if t.intent)),
        "tools": _ranked(Counter(a.tool for a in actions if a.status in ("executed", "undone"))),
        "undone_tools": _ranked(Counter(a.tool for a in actions if a.status == "undone")),
        "rejections": _ranked(Counter(a.rejection_code for a in actions if a.rejection_code)),
    }


def _percentile(values: list[int], share: float) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(math.ceil(share * len(ordered)) - 1, 0)]


async def health(db: AsyncSession, days: int) -> Report:
    """Is anything failing or slow: Sarvam calls as they went, and errors in the app."""
    since = _since(days)
    table = views.usage
    rows = list(
        (
            await db.execute(
                select(table).where(table.c.created_at >= since, table.c.status != "mock")
            )
        ).all()
    )
    errors = (
        await db.execute(select(views.errors).where(views.errors.c.created_at >= since))
    ).all()
    reports = (
        await db.execute(
            select(views.reports)
            .where(views.reports.c.created_at >= since)
            .order_by(views.reports.c.created_at.desc())
            .limit(50)
        )
    ).all()
    by_product: dict[str, list[Any]] = defaultdict(list)
    for row in rows:
        by_product[row.product].append(row)

    def failed(items: list[Any]) -> float | None:
        return _share(sum(r.status == "error" for r in items), len(items))

    products = []
    for name, items in sorted(by_product.items()):
        latencies = [r.latency_ms for r in items if r.status == "ok"]
        products.append(
            {
                "product": name,
                "model": items[-1].model,
                "calls": len(items),
                "error_rate": failed(items),
                "p50_ms": _percentile(latencies, 0.5),
                "p95_ms": _percentile(latencies, 0.95),
            }
        )
    return {
        "calls": len(rows),
        "error_rate": failed(rows),
        "app_errors": len(errors),
        "reports": [
            {"date": str(r.created_at.date()), "kind": r.kind, "message": r.message}
            for r in reports
        ],
        "products": products,
        "per_day": _per_day([r.created_at.date() for r in rows], days),
        "errors": [
            {"message": message, "route": route, "count": count}
            for (message, route), count in Counter(
                (e.message, e.route) for e in errors
            ).most_common(20)
        ],
    }

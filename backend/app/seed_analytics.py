"""Made-up traffic for trying the admin pages. Never for production.

AI calls and their cost are never made up: that screen shows only calls that happened.

`python -m app.seed_analytics --host <start of the database host>` adds it (replacing any earlier
run); add `--remove` to only take it away. Every row is marked: accounts end in `DOMAIN`, their
events hang off their `actor_id`, anonymous touches have a `seed-` visitor and errors the version
`seed`. The accounts can't be signed in to.
"""

import argparse
import asyncio
import random
import secrets
import uuid
from datetime import datetime, timedelta

from sqlalchemy import delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.countries import COUNTRIES
from app.custom_types.telemetry import TouchIn
from app.orm.models import (
    AttributionTouch,
    ClientError,
    DailyActivity,
    SarvamUsage,
    TelemetryEvent,
    User,
    UserStreak,
    utcnow,
)
from app.orm.session import SessionLocal, engine
from app.services.auth.passwords import hash_password
from app.services.telemetry import service as telemetry
from app.services.telemetry.channels import classify

DOMAIN = "@seed.zeno.invalid"
DAYS = 60
ACCOUNTS = 160

# (weight, tags, share of visitors who sign up)
SOURCES = [
    (22, TouchIn(source="sarvam", medium="referral", campaign="yearend_hackathon"), 0.30),
    (12, TouchIn(source="github", medium="referral", campaign="yearend_hackathon"), 0.18),
    (14, TouchIn(source="x", medium="social", campaign="yearend_hackathon"), 0.09),
    (10, TouchIn(source="linkedin", medium="social", campaign="yearend_hackathon"), 0.14),
    (8, TouchIn(source="discord", medium="social", campaign="yearend_hackathon"), 0.20),
    (12, TouchIn(referrer="www.google.com"), 0.08),
    (4, TouchIn(referrer="chatgpt.com"), 0.12),
    (3, TouchIn(source="newsletter", medium="email", campaign="december_digest"), 0.15),
    (15, TouchIn(), 0.10),
]
PEOPLE = [("IN", "Asia/Kolkata", 70), ("US", "America/New_York", 12), ("GB", "Europe/London", 8),
          ("SG", "Asia/Singapore", 6), ("AE", "Asia/Dubai", 4)]  # fmt: skip
TOOLS = ["water.add", "task.add", "expense.add", "habit.tick", "steps.add", "reading.log",
         "block.add", "note.add", "event.add", "mood.set"]  # fmt: skip
PAGES = ["/", "/calendar", "/goals", "/health", "/wallet", "/journal", "/reading", "/review"]
ERRORS = [("TypeError: Failed to fetch", "/"), ("NotAllowedError: Permission denied", "/journal"),
          ("ResizeObserver loop limit exceeded", "/calendar")]  # fmt: skip


async def remove(db: AsyncSession) -> int:
    ids = list(await db.scalars(select(User.id).where(User.email.endswith(DOMAIN))))
    for user_id in ids:
        await telemetry.forget(db, user_id)
    for model in (SarvamUsage, DailyActivity, UserStreak):
        await db.execute(delete(model).where(model.user_id.in_(ids)))
    await db.execute(delete(User).where(User.id.in_(ids)))
    await db.execute(
        delete(AttributionTouch).where(AttributionTouch.visitor_id.startswith("seed-"))
    )
    await db.execute(delete(ClientError).where(ClientError.app_version == "seed"))
    await db.commit()
    return len(ids)


def _touch(raw: TouchIn, kind: str, at: datetime, **who: str) -> dict[str, object]:
    return {**classify(raw).__dict__, "kind": kind, "created_at": at,
            "visitor_id": None, "actor_id": None, **who}  # fmt: skip


async def add(db: AsyncSession) -> int:
    random.seed(2026)
    now = utcnow()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    password = await hash_password(secrets.token_urlsafe(32))  # nobody knows it

    # Later days are busier, ending in a hackathon week.
    ages = random.choices(range(DAYS), [1 + 6 * (a < 8) + 2 * (a < 25) for a in range(DAYS)],
                          k=ACCOUNTS)  # fmt: skip
    accounts = []
    for index, age in enumerate(sorted(ages, reverse=True)):
        source = random.choices(SOURCES, [w for w, _, _ in SOURCES])[0]
        country, zone, _ = random.choices(PEOPLE, [w for *_, w in PEOPLE])[0]
        created = min(
            today - timedelta(days=age) + timedelta(seconds=random.randint(0, 86_000)), now
        )
        onboarded = random.random() < 0.82
        consented = random.random() < 0.55
        active = []
        if onboarded and random.random() < 0.85:
            keen = random.random() ** 1.5  # a few stay for weeks, most drift off
            active = [
                (created + timedelta(days=n)).date()
                for n in range(age + 1)
                if n == 0 or random.random() < keen * 0.95**n + 0.04
            ]
        user = User(
            email=f"user{index:03}{DOMAIN}", password_hash=password, display_name="Seed",
            country=country, timezone=zone, locale=COUNTRIES[country].locale,
            currency=COUNTRIES[country].currency, telemetry_consent=consented,
            terms_accepted_at=created, created_at=created,
            last_active_at=datetime.combine(active[-1], created.time()) if active else created,
            onboarded_at=created if onboarded else None,
        )  # fmt: skip
        db.add(user)
        accounts.append((user, source, created, active, consented))
    await db.flush()

    activity, streaks, events, touches = [], [], [], []
    for user, source, created, active, consented in accounts:
        raw = source[1]
        day = created.replace(hour=0, minute=0, second=0, microsecond=0)
        touches.append(_touch(raw, "signup", day, visitor_id=f"seed-{uuid.uuid4().hex}"))
        actor = telemetry.actor_id(user.id)
        if consented:
            touches.append(_touch(raw, "first", created, actor_id=actor))
            latest = raw if random.random() < 0.7 else random.choice(SOURCES[:5])[1]
            touches.append(_touch(latest, "last", created, actor_id=actor))

        run = longest = 0
        previous = None
        for date in active:
            run = run + 1 if previous and (date - previous).days == 1 else 1
            longest, previous = max(longest, run), date
            count = random.randint(1, 9)
            activity.append(
                {"user_id": user.id, "date": date, "kept": True, "actions_count": count}
            )
            at = min(datetime.combine(date, created.time()), now)
            if not consented:
                continue
            spoken = "llm" if random.random() < 0.6 else "ui"
            used = random.choices(TOOLS, [10, 9, 7, 7, 4, 4, 3, 2, 2, 2], k=random.randint(1, 3))
            seen = [("tools_executed", {"tools": used, "source": spoken, "count": len(used)})]
            seen += [
                ("page_viewed", {"page": page})
                for page in random.choices(PAGES, [12, 4, 3, 4, 3, 2, 2, 1], k=3)
            ]
            events += [
                {"client_event_id": str(uuid.uuid4()), "actor_id": actor, "name": name,
                 "props_json": props, "platform": "web", "locale": user.locale, "created_at": at}
                for name, props in seen
            ]  # fmt: skip
        current = run if previous and (now.date() - previous).days <= 1 else 0
        level = next(
            name
            for floor, name in (
                (30, "30+"),
                (14, "14-29"),
                (7, "7-13"),
                (3, "3-6"),
                (1, "1-2"),
                (0, "0"),
            )
            if current >= floor
        )
        streaks.append(
            {"user_id": user.id, "current": current, "longest": longest, "level": level,
             "updated_at": now}
        )  # fmt: skip

    # Visitors who didn't sign up, in the proportion each source converts.
    for _, source, created, _, _ in accounts:
        day = created.replace(hour=0, minute=0, second=0, microsecond=0)
        for _ in range(max(1, round(random.uniform(0.6, 1.4) / source[2]))):
            touches.append(_touch(source[1], "visit", day, visitor_id=f"seed-{uuid.uuid4().hex}"))

    errors = [
        {"message": message, "route": route, "app_version": "seed",
         "created_at": now - timedelta(days=random.randint(0, 20))}
        for message, route in random.choices(ERRORS, [6, 3, 2], k=23)
    ]  # fmt: skip

    for model, rows in (
        (DailyActivity, activity), (UserStreak, streaks),
        (TelemetryEvent, events), (AttributionTouch, touches), (ClientError, errors),
    ):  # fmt: skip
        await db.execute(insert(model), rows)
        print(f"  {model.__tablename__}: {len(rows)}")
    await db.commit()
    return len(accounts)


async def _run(only_remove: bool) -> None:
    async with SessionLocal() as db:
        print(f"removed {await remove(db)} seed accounts")
        if not only_remove:
            print(f"added {await add(db)} seed accounts")
    await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove made-up analytics data.")
    parser.add_argument("--host", required=True, help="start of the database host, as a check")
    parser.add_argument("--remove", action="store_true")
    args = parser.parse_args()
    host = engine.url.host or engine.url.database or ""
    if len(args.host) < 8 or not host.startswith(args.host):
        parser.error(f"--host doesn't match the configured database ({host.split('.')[0]})")
    asyncio.run(_run(args.remove))


if __name__ == "__main__":
    main()

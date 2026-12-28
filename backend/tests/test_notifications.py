from datetime import date, datetime, time, timedelta

from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import select
from test_tools import onboard, run

from app.orm.models import Notification, Reminder, User
from app.services.notifications import engine

# A winter day, so London time is UTC.
DAY = date(2027, 1, 12)


def at(hour: int, minute: int = 0, on: date = DAY) -> datetime:
    return datetime.combine(on, time(hour, minute))


async def refresh(db: Sessions, now: datetime) -> datetime | None:
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        return await engine.refresh(session, user, now)


async def kinds(db: Sessions) -> list[str]:
    async with db() as session:
        rows = await session.scalars(select(Notification).order_by(Notification.due_at))
        return [n.kind for n in rows]


async def remind(db: Sessions, when: datetime) -> None:
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        session.add(Reminder(user_id=user.id, text="Call mum", at=when))
        await session.commit()


async def test_reminder_fires_once_and_says_when_to_ask_next(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    await remind(db, at(9, 30))
    assert await refresh(db, at(9)) == at(9, 30)
    assert await kinds(db) == []
    await refresh(db, at(9, 30))
    await refresh(db, at(9, 31))
    assert await kinds(db) == ["reminder"]


async def test_quiet_hours_hold_nudges_but_not_reminders(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await remind(db, at(23))
    await refresh(db, at(23))
    assert await kinds(db) == ["close_day", "reminder"]  # 21:00, then the user's own 23:00


async def test_each_nudge_follows_its_state_and_toggle(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await refresh(db, at(11))
    assert await kinds(db) == ["water"]
    res = await client.patch("/api/v1/me/settings", json={"notification_prefs": {"water": False}})
    assert res.status_code == 200, res.text
    await refresh(db, at(15))
    assert await kinds(db) == ["water"]
    await refresh(db, at(21))
    assert await kinds(db) == ["water", "close_day"]


async def test_late_and_cancelled(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await client.patch("/api/v1/me/settings", json={"notification_prefs": {"water": False}})
    await remind(db, at(9))
    await refresh(db, at(12))
    async with db() as session:
        assert (
            (await session.scalars(select(Notification))).one().body.endswith("(was due at 09:00)")
        )
        session.add(Reminder(user_id=1, text="Gone", at=at(12, 30), deleted_at=at(12)))
        await session.commit()
    await refresh(db, at(13))
    assert await kinds(db) == ["reminder"]


async def test_local_time_follows_daylight_saving(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    summer = date(2027, 7, 12)
    await refresh(db, at(20, 1, summer))  # 21:01 in London
    assert "close_day" in await kinds(db)


async def test_inbox_read_and_foreign_ids(client: AsyncClient) -> None:
    await onboard(client)
    today = date.today()
    await run(client, "bill.add", name="Rent", amount_minor=1000, due_date=str(today))
    box = (await client.get("/api/v1/notifications")).json()
    assert box["next_at"].endswith("Z") and box["prefs"]["bill"] is True
    assert (await client.post("/api/v1/notifications/999/read")).status_code == 204
    assert (await client.post("/api/v1/notifications/read-all")).status_code == 204
    assert (await client.get("/api/v1/notifications")).json()["unread"] == 0


def test_water_slots_are_in_order() -> None:
    assert [slot for slot, _ in engine.WATER_SLOTS] == sorted(s for s, _ in engine.WATER_SLOTS)
    assert engine.BLOCK_LEAD == timedelta(minutes=10)

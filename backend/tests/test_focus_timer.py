from datetime import datetime, timedelta
from typing import Any

from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import select
from test_companion import say
from test_tools import TODAY, day, onboard, rejected, run, undo

from app.orm.models import FocusSession, Notification, Pref, User
from app.services.day import focus_timer
from app.services.notifications import engine
from app.services.tools.context import now_utc


async def timer(client: AsyncClient) -> dict[str, Any] | None:
    return (await day(client))["focus"]["timer"]


async def pass_time(db: Sessions, minutes: float) -> None:
    """As if `minutes` went by: a running timer's end comes that much closer."""
    async with db() as session:
        row = (await session.scalars(select(Pref).where(Pref.key == focus_timer.KEY))).one()
        value = dict(row.value_json)
        ends = datetime.fromisoformat(value["ends_at"]) - timedelta(minutes=minutes)
        row.value_json = value | {"ends_at": ends.isoformat()}
        await session.commit()


async def sessions(db: Sessions) -> list[int]:
    async with db() as session:
        return [s.minutes for s in await session.scalars(select(FocusSession))]


async def test_start_pause_resume_and_change_the_length(client: AsyncClient) -> None:
    await onboard(client)
    assert await timer(client) is None
    started = await run(client, "focus.start", minutes=30)
    assert started["executed"][0]["summary"] == "Focus timer started · 30 min"
    shown = await timer(client)
    assert shown and shown["running"] and shown["minutes"] == 30
    assert 1795 <= shown["left_seconds"] <= 1800 and shown["ends_at"].endswith("Z")

    paused = await run(client, "focus.pause")
    assert paused["executed"][0]["summary"] == "Focus timer paused · 30 min left"
    shown = await timer(client)
    assert shown and not shown["running"] and shown["ends_at"] is None
    rejected(await run(client, "focus.pause"), "no_change")

    assert (await run(client, "focus.update", add_minutes=10))["outcome"] == "executed"
    shown = await timer(client)
    assert shown and shown["minutes"] == 40 and not shown["running"]
    resumed = await run(client, "focus.resume")
    assert resumed["executed"][0]["summary"] == "Focus timer resumed · 40 min left"

    changed = await run(client, "focus.update", minutes=15)
    assert changed["executed"][0]["summary"] == "Focus timer set to 15 min · 15 min left"
    rejected(await run(client, "focus.update", minutes=15), "no_change")
    rejected(await run(client, "focus.update", add_minutes=-20), "rule_violation:length")


async def test_a_length_shorter_than_the_time_gone_by_is_refused(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    await run(client, "focus.start", minutes=50)
    await pass_time(db, 20)
    rejected(await run(client, "focus.update", minutes=20), "rule_violation:too_short")
    assert (await run(client, "focus.update", minutes=21))["outcome"] == "executed"
    shown = await timer(client)
    assert shown and 55 <= shown["left_seconds"] <= 60


async def test_no_timer_and_bad_args(client: AsyncClient) -> None:
    await onboard(client)
    for tool in ("focus.pause", "focus.resume", "focus.stop"):
        rejected(await run(client, tool), "rule_violation:no_timer")
    rejected(await run(client, "focus.update", minutes=30), "rule_violation:no_timer")
    for args in ({}, {"minutes": 30, "add_minutes": 5}, {"add_minutes": 0}):
        assert (await run(client, "focus.update", **args))["outcome"] == "failed"
    assert (await run(client, "focus.start", minutes=241))["outcome"] == "failed"
    started = await run(client, "focus.start")
    assert started["executed"][0]["summary"] == "Focus timer started · 25 min"


async def test_stop_saves_what_was_focused_and_undo_brings_the_timer_back(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    await run(client, "focus.start", minutes=50)
    await pass_time(db, 18)
    stopped = await run(client, "focus.stop")
    assert stopped["executed"][0]["summary"] == "Focus timer stopped · 18 min saved"
    assert await timer(client) is None
    assert (await day(client))["focus"] == {"minutes": 18, "sessions": 1, "timer": None}

    assert (await undo(client, batch_id=stopped["batch_id"])).status_code == 200
    assert await sessions(db) == []
    shown = await timer(client)
    assert shown and shown["running"] and shown["minutes"] == 50


async def test_short_or_discarded_sessions_are_not_saved(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await run(client, "focus.start", minutes=25)
    await pass_time(db, 3)
    assert (await run(client, "focus.stop"))["executed"][0]["summary"] == "Focus timer stopped"
    await run(client, "focus.start", minutes=25)
    await pass_time(db, 20)
    assert (await run(client, "focus.stop", save=False))["outcome"] == "executed"
    assert await sessions(db) == []


async def test_a_new_timer_replaces_the_old_and_undo_restores_it(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "focus.start", minutes=50)
    await run(client, "focus.pause")
    again = await run(client, "focus.start", minutes=10)
    shown = await timer(client)
    assert shown and shown["minutes"] == 10 and shown["running"]
    await undo(client, batch_id=again["batch_id"])
    shown = await timer(client)
    assert shown and shown["minutes"] == 50 and not shown["running"]


async def test_a_finished_timer_is_logged_and_announced_once(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    await run(client, "focus.start", minutes=25)
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        ends = (await focus_timer.current(session, user.id)).ends_at  # type: ignore[union-attr]
        # The inbox asks again when the timer ends, quiet hours or not.
        assert await engine.refresh(session, user, now_utc()) == ends
    await pass_time(db, 25)
    shown = await day(client)  # looking at the day finishes it
    assert shown["focus"] == {"minutes": 25, "sessions": 1, "timer": None}
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        await engine.refresh(session, user, now_utc())
        found = (await session.scalars(select(Notification))).all()
    focus = [n for n in found if n.kind == "focus"]
    assert len(focus) == 1 and focus[0].title == "Focus session done"
    assert focus[0].body == "25 min of focus, saved to your day."
    assert await sessions(db) == [25]
    # Another look, from the inbox, finds nothing more to do.
    assert (await client.get("/api/v1/notifications")).status_code == 200
    assert await sessions(db) == [25]


async def test_finishing_respects_the_toggle_and_the_daily_cap(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    res = await client.patch("/api/v1/me/settings", json={"notification_prefs": {"focus": False}})
    assert res.status_code == 200, res.text
    for _ in range(4):
        await run(client, "focus.log", minutes=240, date=str(TODAY))
    await run(client, "focus.start", minutes=30)
    await pass_time(db, 30)
    assert (await day(client))["focus"]["timer"] is None
    assert await sessions(db) == [240] * 4  # a full day already: nothing more is logged
    async with db() as session:
        found = await session.scalars(select(Notification).where(Notification.kind == "focus"))
        assert not found.all()


async def test_the_companion_runs_the_timer(client: AsyncClient) -> None:
    await onboard(client)
    res = await say(client, "start a 30 minute focus timer")
    assert [e["tool"] for e in res["executed"]] == ["focus.start"], res
    shown = await timer(client)
    assert shown and shown["minutes"] == 30
    res = await say(client, "add 10 minutes to the timer")
    assert [e["tool"] for e in res["executed"]] == ["focus.update"], res
    res = await say(client, "pause the timer")
    assert res["executed"][0]["summary"] == "Focus timer paused · 40 min left"
    res = await say(client, "cancel the timer")
    assert [e["tool"] for e in res["executed"]] == ["focus.stop"], res
    assert await timer(client) is None

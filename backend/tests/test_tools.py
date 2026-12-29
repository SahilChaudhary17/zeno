import re
import uuid
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import func, select
from test_auth import signup

from app.custom_types.tools import HandlerResult
from app.orm.models import Task, ToolExecution, User
from app.services.tools import executor
from app.services.tools.registry import TOOLS

TZ = "Europe/London"
TODAY = datetime.now(ZoneInfo(TZ)).date()
SPEC = Path(__file__).parents[1] / "TOOLS.md"


async def onboard(client: AsyncClient) -> None:
    await signup(client)
    res = await client.post(
        "/api/v1/onboarding/complete", json={"display_name": "Sam", "timezone": TZ}
    )
    assert res.status_code == 200


async def run(client: AsyncClient, tool: str, **args: Any) -> dict[str, Any]:
    res = await client.post(
        "/api/v1/tools/execute",
        json={"request_id": str(uuid.uuid4()), "tool": tool, "args": args},
    )
    assert res.status_code == 200, res.text
    return res.json()


async def day(client: AsyncClient, when: Any = TODAY) -> dict[str, Any]:
    return (await client.get(f"/api/v1/day/{when}")).json()


async def undo(client: AsyncClient, **body: Any) -> Any:
    return await client.post(
        "/api/v1/companion/undo", json={"request_id": str(uuid.uuid4()), **body}
    )


def rejected(res: dict[str, Any], code: str) -> None:
    assert res["outcome"] == "failed", res
    assert res["rejected"][0]["code"] == code, res


def test_registry_matches_the_spec_table() -> None:
    documented = set(re.findall(r"^\| `([a-z_]+\.[a-z_]+)` \|", SPEC.read_text("utf-8"), re.M))
    assert documented == set(TOOLS)
    for name, spec in TOOLS.items():
        assert spec.name == name
        assert spec.description and spec.summary_template and spec.sources
        assert spec.tier in (1, 2, 3) and spec.version >= 1 and spec.max_per_turn >= 1
        assert spec.args_model.model_config.get("extra") == "forbid"


async def test_ui_write_executes_and_is_visible(client: AsyncClient) -> None:
    await onboard(client)
    res = await run(client, "water.add", glasses=2)
    assert res["outcome"] == "executed"
    assert res["reply_text"] == "Logged 2 glass(es) of water."
    assert (await day(client))["water"]["value"] == 2


async def test_unauthenticated_and_unknown_tool(client: AsyncClient) -> None:
    res = await client.post(
        "/api/v1/tools/execute", json={"request_id": "abcdefgh", "tool": "water.add", "args": {}}
    )
    assert res.status_code == 401
    await onboard(client)
    rejected(await run(client, "db.drop_all"), "unknown_tool")
    rejected(await run(client, "water.add", glasses=2, extra=1), "invalid_args")
    rejected(await run(client, "water.add", glasses="lots"), "invalid_args")


async def test_same_request_id_executes_once(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    body = {"request_id": "11111111-aaaa", "tool": "water.add", "args": {"glasses": 1}}
    first = (await client.post("/api/v1/tools/execute", json=body)).json()
    second = (await client.post("/api/v1/tools/execute", json=body)).json()
    assert first == second
    assert (await day(client))["water"]["value"] == 1


async def test_water_has_no_daily_cap_and_undo(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "water.add", glasses=30)
    extra = await run(client, "water.add", glasses=15)
    rejected(await run(client, "water.add", glasses=0), "invalid_args")
    assert (await day(client))["water"]["value"] == 45
    assert (await undo(client, batch_id=extra["batch_id"])).status_code == 200
    assert (await day(client))["water"]["value"] == 30


async def test_tasks_top_three_complete_undo(client: AsyncClient) -> None:
    await onboard(client)
    ids = []
    for title in ("a", "b", "c"):
        res = await run(client, "task.create", title=title, top_three=True)
        assert res["outcome"] == "executed"
    snap = await day(client)
    ids = [t["id"] for t in snap["tasks"]]
    full = await run(client, "task.create", title="d", top_three=True)
    rejected(full, "rule_violation:top_three_full")

    done = await run(client, "task.complete", task_ref=ids[0])
    assert (await day(client))["tasks"][0]["done"] is True
    rejected(await run(client, "task.complete", task_ref=ids[0]), "rule_violation:already_done")

    res = await undo(client, execution_ids=[done["executed"][0]["execution_id"]])
    assert res.status_code == 200
    assert all(not t["done"] for t in (await day(client))["tasks"])

    await run(client, "task.complete", task_ref=ids[1])
    await run(client, "task.uncomplete", task_ref=ids[1])
    assert all(not t["done"] for t in (await day(client))["tasks"])
    assert (await day(client))["score"] == 0


async def test_update_and_delete_task_and_restore(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "task.create", title="Write", minutes=30, category="work")
    task = (await day(client))["tasks"][0]
    assert (task["estimate_minutes"], task["category"]) == (30, "work")

    await run(client, "task.update", task_ref=task["id"], title="Write more", top_three=True)
    assert (await day(client))["tasks"][0]["title"] == "Write more"

    deleted = await run(client, "task.delete", task_ref=task["id"])
    assert (await day(client))["tasks"] == []
    assert (await undo(client, batch_id=deleted["batch_id"])).status_code == 200
    assert len((await day(client))["tasks"]) == 1

    rejected(await run(client, "task.update", task_ref=task["id"]), "invalid_args")


async def test_undo_blocked_when_the_row_changed_since(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "task.create", title="x")
    task_id = (await day(client))["tasks"][0]["id"]
    done = await run(client, "task.complete", task_ref=task_id)
    await run(client, "task.uncomplete", task_ref=task_id)  # changes the row again
    res = await undo(client, execution_ids=[done["executed"][0]["execution_id"]])
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "undo_blocked"


async def test_blocks_overlap_move_shift(client: AsyncClient) -> None:
    await onboard(client)
    mk = {"date": str(TODAY), "kind": "focus"}
    first = await run(client, "block.create", title="Deep", start="09:00", end="10:00", **mk)
    assert first["outcome"] == "executed"
    rejected(
        await run(client, "block.create", title="Clash", start="09:30", end="10:30", **mk),
        "rule_violation:overlap",
    )
    rejected(
        await run(client, "block.create", title="Bad", start="11:00", end="10:00", **mk),
        "rule_violation:bad_range",
    )
    await run(client, "block.create", title="Lunch", start="12:00", end="13:00", **mk)
    block = (await day(client))["blocks"][0]
    await run(client, "block.update", block_ref=block["id"], start="09:30")
    moved = (await day(client))["blocks"][0]
    assert (moved["start"], moved["end"]) == ("09:30", "10:30")  # duration kept

    shifted = await run(client, "block.shift", date=str(TODAY), minutes=30, from_time="09:00")
    starts = [b["start"] for b in (await day(client))["blocks"]]
    assert starts == ["10:00", "12:30"]
    await undo(client, batch_id=shifted["batch_id"])
    assert [b["start"] for b in (await day(client))["blocks"]] == ["09:30", "12:00"]
    rejected(
        await run(client, "block.shift", date=str(TODAY), minutes=60, from_time="23:00"),
        "rule_violation:nothing_to_shift",
    )


async def test_date_window_is_enforced(client: AsyncClient) -> None:
    await onboard(client)
    far = TODAY + timedelta(days=31)
    old = TODAY - timedelta(days=8)
    rejected(await run(client, "steps.set", count=1, date=str(far)), "date_out_of_window")
    rejected(await run(client, "steps.set", count=1, date=str(old)), "date_out_of_window")
    ok = await run(client, "steps.set", count=5000, date=str(TODAY - timedelta(days=7)))
    assert ok["outcome"] == "executed"


async def test_steps_upsert_and_undo(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "steps.set", count=1000, date=str(TODAY))
    second = await run(client, "steps.set", count=4000, date=str(TODAY))
    assert (await day(client))["steps"]["value"] == 4000
    await undo(client, batch_id=second["batch_id"])
    assert (await day(client))["steps"]["value"] == 1000


async def test_habits_mood_focus(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "habit.create", name="Move", target_per_week=4)
    habit = (await day(client))["habits"][0]
    await run(client, "habit.log", habit_ref=habit["id"], date=str(TODAY))
    rejected(
        await run(client, "habit.log", habit_ref=habit["id"], date=str(TODAY)),
        "rule_violation:already_logged",
    )
    assert (await day(client))["habits"][0]["streak"] == 1
    await run(client, "habit.unlog", habit_ref=habit["id"], date=str(TODAY))
    assert (await day(client))["habits"][0]["done_dates"] == []

    await run(client, "mood.set", value="good", date=str(TODAY))
    await run(client, "mood.set", value="low", date=str(TODAY))
    assert (await day(client))["mood"] == "low"

    await run(client, "focus.log", minutes=25, date=str(TODAY))
    assert (await day(client))["focus"] == {"minutes": 25, "sessions": 1, "timer": None}
    rejected(await run(client, "focus.log", minutes=3, date=str(TODAY)), "invalid_args")


async def test_reading_money_bills_events_notes(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "book.set_current", title="Emma", total_pages=300, current_page=10)
    book = (await day(client))["book"]
    assert book["current_page"] == 10

    spend = {"label": "Coffee", "category": "food", "date": str(TODAY)}
    res = await run(client, "expense.add", amount_minor=450, **spend)
    currency = (await day(client))["money"]["currency"]
    assert res["reply_text"] == f"Logged 4.50 {currency} · Coffee."
    assert (await day(client))["money"]["spent_minor"] == 450
    rejected(
        await run(client, "expense.add", amount_minor=100, currency="XXX", **spend),
        "currency_mismatch",
    )

    await run(client, "bill.create", name="Phone", amount_minor=2000, due_date=str(TODAY))
    bill = (await day(client))["bills"][0]
    await run(client, "bill.mark_paid", bill_ref=bill["id"])
    assert (await day(client))["bills"] == []
    again = await run(client, "bill.mark_paid", bill_ref=bill["id"])
    rejected(again, "rule_violation:already_paid")

    await run(client, "event.create", title="Trip", date=str(TODAY), kind="trip")
    assert len((await day(client))["events"]) == 1
    await run(client, "note.add", text="  hello  ")
    assert (await day(client))["notes"][0]["text"] == "hello"


async def test_reading_pages_and_past_end(client: AsyncClient, db: Sessions) -> None:
    from app.orm.models import Book

    await onboard(client)
    await run(client, "book.set_current", title="Emma", total_pages=100, current_page=90)
    async with db() as session:
        book_id = await session.scalar(select(Book.id))
    rejected(
        await run(client, "reading.log_pages", book_ref=book_id, pages=20, date=str(TODAY)),
        "rule_violation:past_end",
    )
    ok = await run(client, "reading.log_pages", book_ref=book_id, pages=10, date=str(TODAY))
    assert (await day(client))["book"] is None  # finished, so no longer the current book
    async with db() as session:
        assert (await session.get_one(Book, book_id)).current_page == 100
    await undo(client, batch_id=ok["batch_id"])
    assert (await day(client))["book"]["current_page"] == 90


async def test_gratitude_journal_and_close_day_raise_score_and_streak(
    client: AsyncClient,
) -> None:
    await onboard(client)
    for text in ("a", "b", "c"):
        await run(client, "gratitude.add", text=text, date=str(TODAY))
    rejected(
        await run(client, "gratitude.add", text="d", date=str(TODAY)),
        "rule_violation:gratitude_full",
    )
    await run(client, "journal.write", text="hi", date=str(TODAY))
    await run(client, "journal.write", text="hi again", date=str(TODAY))
    closed = await run(client, "day.close", date=str(TODAY))
    assert closed["outcome"] == "executed"
    snap = await day(client)
    assert snap["closed"] is True and len(snap["gratitude"]) == 3
    assert snap["score"] == 10
    assert snap["streak"]["current"] == 1  # six actions keep the day
    rejected(await run(client, "day.close", date=str(TODAY)), "rule_violation:already_closed")


async def test_reminder_must_be_in_the_future(client: AsyncClient) -> None:
    await onboard(client)
    rejected(
        await run(
            client,
            "reminder.create",
            text="x",
            date=str(TODAY - timedelta(days=1)),
            time="09:00",
        ),
        "rule_violation:in_the_past",
    )
    tomorrow = TODAY + timedelta(days=1)
    ok = await run(client, "reminder.create", text="Call Ana", date=str(tomorrow), time="09:00")
    assert ok["outcome"] == "executed"


async def test_other_users_rows_look_nonexistent(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await run(client, "task.create", title="mine")
    task_id = (await day(client))["tasks"][0]["id"]
    await client.post("/api/v1/auth/logout")

    from test_auth import SIGNUP

    other = {**SIGNUP, "email": "eve@example.com"}
    await client.post("/api/v1/auth/signup", json=other)
    await client.post("/api/v1/onboarding/complete", json={"display_name": "Eve", "timezone": TZ})
    rejected(await run(client, "task.complete", task_ref=task_id), "unknown_ref")
    rejected(await run(client, "task.delete", task_ref=9999), "unknown_ref")
    rejected(await run(client, "task.delete", task_ref="abc"), "unknown_ref")
    async with db() as session:
        done = await session.scalar(select(Task.completed_at).where(Task.id == task_id))
    assert done is None


async def test_failed_handler_rolls_back_the_batch(
    client: AsyncClient, db: Sessions, monkeypatch: Any
) -> None:
    await onboard(client)

    async def boom(ctx: Any, args: Any) -> HandlerResult:
        ctx.db.add(Task(user_id=ctx.uid, date=ctx.today, title="ghost"))
        await ctx.db.flush()
        raise RuntimeError("crash")

    monkeypatch.setitem(TOOLS, "note.add", replace(TOOLS["note.add"], handler=boom))
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        res = await executor.execute(
            session,
            user,
            request_id="rollback-1",
            source="ui",
            calls=[("water.add", {"glasses": 1}), ("note.add", {"text": "x"})],
        )
    assert res.outcome == "failed" and res.executed == []
    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(Task)) == 0
        assert (await day(client))["water"]["value"] == 0


async def test_adversarial_batches(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        calls: list[tuple[str, dict[str, Any]]] = [("water.add", {"glasses": 1})] * 2
        calls += [("water.add", {"glasses": i}) for i in range(2, 4)]
        calls += [("nope.nope", {}), ("task.complete", {"task_ref": "t99"})]
        res = await executor.execute(
            session, user, request_id="adversarial-1", source="llm", calls=calls, refs={}
        )
    codes = [r.code for r in res.rejected]
    assert "duplicate" in codes and "unknown_tool" in codes and "unknown_ref" in codes
    assert res.outcome == "executed" and len(res.executed) == 3
    # llm source cannot use ui-only tools, and invented refs resolve to nothing
    async with db() as session:
        user = (await session.scalars(select(User))).one()
        res = await executor.execute(
            session,
            user,
            request_id="adversarial-2",
            source="llm",
            calls=[("day.close", {"date": str(TODAY)}), ("task.delete", {"task_ref": "t1"})],
            refs={},
        )
    assert [r.code for r in res.rejected] == ["tool_not_allowed", "unknown_ref"]
    async with db() as session:
        assert await session.scalar(select(func.count()).select_from(ToolExecution)) >= 1


async def test_activity_lists_executions_and_undo(client: AsyncClient) -> None:
    await onboard(client)
    res = await run(client, "note.add", text="hello")
    items = (await client.get("/api/v1/activity")).json()
    assert [i["status"] for i in items] == ["executed"]
    await undo(client, batch_id=res["batch_id"])
    assert (await client.get("/api/v1/activity")).json()[0]["status"] == "undone"
    assert (await day(client))["notes"] == []
    assert (await client.get("/api/v1/tools")).json()[0]["name"]


async def test_timed_events_are_the_days_meetings(client: AsyncClient) -> None:
    await onboard(client)
    when = {"date": str(TODAY), "kind": "other"}
    await run(client, "event.create", title="Standup", start="09:30", **when)
    await run(client, "event.create", title="Review", start="14:00", end="15:15", **when)
    await run(client, "event.create", title="Holiday", date=str(TODAY), kind="trip")
    later = TODAY + timedelta(days=1)
    await run(
        client, "event.create", title="Tomorrow", date=str(later), kind="other", start="10:00"
    )

    meetings = (await day(client))["meetings"]

    assert [(m["title"], m["start"], m["end"]) for m in meetings] == [
        ("Standup", "09:30", "10:00"),
        ("Review", "14:00", "15:15"),
    ]
    events = {e["title"]: e for e in (await day(client))["events"]}
    assert events["Review"]["start"] == "14:00" and events["Review"]["end"] == "15:15"
    assert events["Holiday"]["start"] is None
    assert [m["title"] for m in (await day(client, later))["meetings"]] == ["Tomorrow"]

    await run(client, "event.delete", event_ref=meetings[0]["id"])
    assert [m["title"] for m in (await day(client))["meetings"]] == ["Review"]

"""Tasks end to end: editing, the top-three limit as tasks move between days, undo, and what the
model sees and may do with them."""

import json
import uuid
from datetime import date, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from test_companion import calls, say, turn
from test_habits import Model
from test_tools import TODAY, day, onboard, rejected, run, undo

from app.services.sarvam import client as sarvam

YESTERDAY = TODAY - timedelta(days=1)
TOMORROW = TODAY + timedelta(days=1)
WEEK = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def next_weekday(name: str) -> date:
    """What "Friday" means to the model: the next one after today, 1 to 7 days on."""
    return TODAY + timedelta(days=(WEEK.index(name) - TODAY.weekday() - 1) % 7 + 1)


async def add(client: AsyncClient, title: str, when: date = TODAY, **args: Any) -> dict[str, Any]:
    res = await run(client, "task.create", title=title, date=str(when), **args)
    assert res["outcome"] == "executed", res
    return await find(client, title, when)


async def find(client: AsyncClient, title: str, when: date = TODAY) -> dict[str, Any]:
    snap = await day(client, when)
    return next(t for t in [*snap["tasks"], *snap["overdue_tasks"]] if t["title"] == title)


async def titles(client: AsyncClient, when: date = TODAY) -> list[str]:
    return [t["title"] for t in (await day(client, when))["tasks"]]


async def starred(client: AsyncClient, when: date) -> list[str]:
    return [t["title"] for t in (await day(client, when))["tasks"] if t["top_three"]]


async def fill_top_three(client: AsyncClient, when: date, prefix: str = "Top") -> None:
    for i in range(3):
        await add(client, f"{prefix} {i}", when, top_three=True)


# --- task.update: editing from the app ---------------------------------------------------------


async def test_update_changes_every_field_and_undo_puts_them_back(client: AsyncClient) -> None:
    await onboard(client)
    task = await add(client, "Write", minutes=30, category="work")
    later = TODAY + timedelta(days=2)
    res = await run(
        client,
        "task.update",
        task_ref=task["id"],
        title="Write the intro",
        date=str(later),
        minutes=45,
        category="life",
    )
    assert res["reply_text"] == "Updated task Write the intro.", res
    assert await titles(client) == []
    moved = await find(client, "Write the intro", later)
    assert (moved["estimate_minutes"], moved["category"]) == (45, "life")

    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    back = await find(client, "Write")
    assert (back["date"], back["estimate_minutes"], back["category"]) == (str(TODAY), 30, "work")


async def test_update_removes_the_estimate_and_category(client: AsyncClient) -> None:
    await onboard(client)
    task = await add(client, "Write", minutes=30, category="work")
    await run(client, "task.update", task_ref=task["id"], minutes=0, category="none")
    after = await find(client, "Write")
    assert (after["estimate_minutes"], after["category"]) == (None, None)


async def test_the_whole_form_unchanged_is_no_change(client: AsyncClient) -> None:
    await onboard(client)
    task = await add(client, "Write", minutes=30)
    form = {"title": "Write", "date": str(TODAY), "minutes": 30, "category": "none"}
    rejected(
        await run(client, "task.update", task_ref=task["id"], top_three=False, **form), "no_change"
    )
    # One field that differs is enough; the rest is left as it is.
    res = await run(
        client, "task.update", task_ref=task["id"], top_three=False, **form | {"minutes": 20}
    )
    assert res["outcome"] == "executed", res
    assert (await find(client, "Write"))["estimate_minutes"] == 20


@pytest.mark.parametrize(
    ("args", "code"),
    [
        ({}, "invalid_args"),
        ({"title": ""}, "invalid_args"),
        ({"title": "x" * 121}, "invalid_args"),
        ({"minutes": 4}, "invalid_args"),
        ({"minutes": 481}, "invalid_args"),
        ({"category": "fun"}, "invalid_args"),
        ({"date": str(TODAY + timedelta(days=31))}, "date_out_of_window"),
        ({"date": str(TODAY - timedelta(days=8))}, "date_out_of_window"),
    ],
)
async def test_update_rejects_bad_args(
    client: AsyncClient, args: dict[str, Any], code: str
) -> None:
    await onboard(client)
    task = await add(client, "Write", minutes=30, category="work")
    rejected(await run(client, "task.update", task_ref=task["id"], **args), code)
    assert await find(client, "Write") == task


@pytest.mark.parametrize("args", [{"minutes": 0}, {"category": "none"}])
async def test_create_has_no_remove_values(client: AsyncClient, args: dict[str, Any]) -> None:
    await onboard(client)
    rejected(await run(client, "task.create", title="Write", **args), "invalid_args")


# --- the top-three limit as tasks move ----------------------------------------------------------


async def test_moving_a_starred_task_into_a_full_day_is_refused(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TOMORROW)
    task = await add(client, "Gym", top_three=True)
    res = await run(client, "task.update", task_ref=task["id"], date=str(TOMORROW))
    rejected(res, "rule_violation:top_three_full")
    when = f"{TOMORROW:%a} {TOMORROW.day} {TOMORROW:%b}"
    assert res["rejected"][0]["reason"] == f"Your top three for {when} is already full", res
    assert await starred(client, TODAY) == ["Gym"]


async def test_full_today_keeps_the_short_message(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    res = await run(client, "task.create", title="More", top_three=True)
    assert res["rejected"][0]["reason"] == "Your top three is already full", res


async def test_moving_unstarred_into_a_full_day_is_fine(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TOMORROW)
    plain = await add(client, "Plain")
    gym = await add(client, "Gym", top_three=True)
    await run(client, "task.update", task_ref=plain["id"], date=str(TOMORROW))
    # Moved and unstarred in one call: it never joins the full three.
    await run(client, "task.update", task_ref=gym["id"], date=str(TOMORROW), top_three=False)
    assert set(await titles(client, TOMORROW)) == {"Top 0", "Top 1", "Top 2", "Plain", "Gym"}
    assert len(await starred(client, TOMORROW)) == 3


async def test_moving_a_starred_task_frees_its_place(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    rejected(
        await run(client, "task.create", title="Fourth", top_three=True),
        "rule_violation:top_three_full",
    )
    first = await find(client, "Top 0")
    await run(client, "task.update", task_ref=first["id"], date=str(TOMORROW))
    assert await starred(client, TOMORROW) == ["Top 0"]  # it keeps its star
    assert (await run(client, "task.create", title="Fourth", top_three=True))[
        "outcome"
    ] == "executed"
    assert len(await starred(client, TODAY)) == 3


async def test_a_done_top_three_task_keeps_its_place(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    await run(client, "task.complete", task_ref=(await find(client, "Top 0"))["id"])
    other = await add(client, "Other")
    rejected(
        await run(client, "task.update", task_ref=other["id"], top_three=True),
        "rule_violation:top_three_full",
    )


async def test_editing_a_starred_task_on_a_full_day_needs_no_free_place(
    client: AsyncClient,
) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    task = await find(client, "Top 1")
    # What the edit form sends: the star as it was, and a new title.
    res = await run(
        client, "task.update", task_ref=task["id"], title="Top one", top_three=True, date=str(TODAY)
    )
    assert res["outcome"] == "executed", res
    assert "Top one" in await starred(client, TODAY)


async def test_late_starred_tasks_count_for_their_own_day_not_today(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, YESTERDAY, "Late")
    assert len((await day(client))["overdue_tasks"]) == 3
    await fill_top_three(client, TODAY)  # yesterday's three take no place today
    assert len(await starred(client, TODAY)) == 3


async def test_moving_a_late_starred_task_to_today_needs_a_free_place(client: AsyncClient) -> None:
    await onboard(client)
    late = await add(client, "Late", YESTERDAY, top_three=True)
    await add(client, "A", top_three=True)
    await add(client, "B", top_three=True)
    await add(client, "C", top_three=True)
    rejected(
        await run(client, "task.update", task_ref=late["id"], date=str(TODAY)),
        "rule_violation:top_three_full",
    )
    assert [t["title"] for t in (await day(client))["overdue_tasks"]] == ["Late"]

    await run(client, "task.delete", task_ref=(await find(client, "C"))["id"])
    assert (await run(client, "task.update", task_ref=late["id"], date=str(TODAY)))[
        "outcome"
    ] == "executed"
    assert (await day(client))["overdue_tasks"] == []
    assert set(await starred(client, TODAY)) == {"A", "B", "Late"}


async def test_a_late_task_cannot_be_chosen_for_todays_three_without_moving(
    client: AsyncClient,
) -> None:
    await onboard(client)
    late = await add(client, "Late", YESTERDAY)
    res = await run(client, "task.set_top_three", task_refs=[late["id"]], date=str(TODAY))
    rejected(res, "rule_violation:wrong_date")


async def test_undoing_a_move_back_into_a_day_that_filled_is_refused(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    gym = await find(client, "Top 0")
    moved = await run(client, "task.update", task_ref=gym["id"], date=str(TOMORROW))
    await add(client, "Newcomer", top_three=True)  # takes the place it left

    res = await undo(client, batch_id=moved["batch_id"])
    assert res.status_code == 409
    when = f"{TODAY:%a} {TODAY.day} {TODAY:%b}"
    assert res.json()["error"]["message"] == f"Can't undo; the top three for {when} is full now."
    assert await starred(client, TOMORROW) == ["Top 0"]
    assert len(await starred(client, TODAY)) == 3


async def test_undoing_a_delete_into_a_day_that_filled_is_refused(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    deleted = await run(client, "task.delete", task_ref=(await find(client, "Top 0"))["id"])
    await add(client, "Newcomer", top_three=True)
    assert (await undo(client, batch_id=deleted["batch_id"])).status_code == 409
    assert "Top 0" not in await titles(client)


async def test_undoing_a_move_with_room_left_works(client: AsyncClient) -> None:
    await onboard(client)
    await fill_top_three(client, TODAY)
    gym = await find(client, "Top 0")
    moved = await run(client, "task.update", task_ref=gym["id"], date=str(TOMORROW))
    assert (await undo(client, batch_id=moved["batch_id"])).status_code == 200
    assert len(await starred(client, TODAY)) == 3


# --- what the model sees -----------------------------------------------------------------------


async def test_the_model_sees_late_tasks_and_the_next_seven_days(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await add(client, "Late", YESTERDAY)
    done_late = await add(client, "Done late", YESTERDAY - timedelta(days=1))
    await run(client, "task.complete", task_ref=done_late["id"])  # ticked today
    await add(client, "Today", minutes=30, category="work", top_three=True)
    await add(client, "In a week", TODAY + timedelta(days=7))
    await add(client, "Too far", TODAY + timedelta(days=8))
    gone = await add(client, "Gone", TOMORROW)
    await run(client, "task.delete", task_ref=gone["id"])
    model = Model(monkeypatch, json.dumps({"type": "answer", "answer": "Busy week."}))

    await say(client, "what's on this week?")
    seen = model.prompts[-1]["snapshot"]["tasks"]
    assert [t["title"] for t in seen] == ["Done late", "Late", "Today", "In a week"]
    assert seen[2] == {
        "ref": seen[2]["ref"],
        "title": "Today",
        "date": str(TODAY),
        "done": False,
        "top_three": True,
        "minutes": 30,
        "category": "work",
    }
    assert seen[0]["done"] is True and seen[1]["done"] is False
    assert all(t["ref"].startswith("t") and "id" not in t for t in seen)


async def test_the_model_is_offered_reopen_and_edit(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await add(client, "Report")
    model = Model(monkeypatch, json.dumps({"type": "answer", "answer": "Ok."}))
    await say(client, "actually I didn't finish the report")
    assert "task__uncomplete" in model.tools[-1]
    Model(monkeypatch, json.dumps({"type": "answer", "answer": "Ok."}))
    await say(client, "move the report to monday")
    assert "task__update" in Model.last_tools


# --- what the model may do ---------------------------------------------------------------------


async def test_the_model_finds_fridays_task_and_moves_it_to_monday(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The same title on two days: the model picks Friday's by its date in the snapshot."""
    await onboard(client)
    friday, monday = next_weekday("fri"), next_weekday("mon")
    other = next(d for d in (TODAY, TOMORROW) if d != friday)
    await add(client, "Gym", other)
    await add(client, "Gym", friday, minutes=60)

    async def complete(system: str, user: str, tools: list, **_: Any) -> str:
        snap = json.loads(user)["snapshot"]
        ref = next(t["ref"] for t in snap["tasks"] if t["date"] == str(friday))
        return calls(("task.update", {"task_ref": ref, "date": str(monday)}))

    monkeypatch.setattr(sarvam, "complete", complete)
    res = await say(client, "move friday's gym task to monday")
    assert res["executed"][0]["summary"] == "Updated task Gym", res
    if friday != monday:
        assert await titles(client, friday) == []
    assert (await find(client, "Gym", monday))["estimate_minutes"] == 60
    assert await titles(client, other) == ["Gym"]  # the other gym task stays


async def test_the_model_reopens_a_done_task_and_it_can_be_undone(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    report = await add(client, "Report")
    await run(client, "task.complete", task_ref=report["id"])
    Model(monkeypatch, calls(("task.uncomplete", {"task_ref": "t1"})))
    chat = str(uuid.uuid4())
    res = await turn(client, chat, "actually I didn't finish the report")
    assert res["executed"][0]["summary"] == "Reopened Report", res
    assert (await find(client, "Report"))["done"] is False

    assert (await turn(client, chat, "undo"))["outcome"] == "executed"
    assert (await find(client, "Report"))["done"] is True


async def test_the_model_reopens_a_late_task_ticked_today(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Done, a late task leaves the late list; it stays in view the day it was ticked."""
    await onboard(client)
    late = await add(client, "Taxes", YESTERDAY)
    await run(client, "task.complete", task_ref=late["id"])
    Model(monkeypatch, calls(("task.uncomplete", {"task_ref": "t1"})))
    res = await say(client, "I didn't finish my taxes after all")
    assert res["executed"][0]["summary"] == "Reopened Taxes", res
    assert [t["title"] for t in (await day(client))["overdue_tasks"]] == ["Taxes"]


@pytest.mark.parametrize(
    ("call", "code"),
    [
        (("task.uncomplete", {"task_ref": "t1"}), "rule_violation:not_done"),
        (("task.uncomplete", {"task_ref": "t9"}), "unknown_ref"),
        (("task.uncomplete", {"task_ref": "h1"}), "unknown_ref"),
        (("task.update", {"task_ref": "t1", "date": str(TOMORROW)}), "top_three_full"),
        (("task.update", {"task_ref": "t1", "title": "Gym"}), "no_change"),
        (("task.update", {"task_ref": "t1", "minutes": 2}), "invalid_args"),
    ],
)
async def test_bad_model_task_calls_change_nothing(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    call: tuple[str, dict[str, Any]],
    code: str,
) -> None:
    await onboard(client)
    await add(client, "Gym", top_three=True)
    await fill_top_three(client, TOMORROW)
    before = await day(client), await day(client, TOMORROW)
    Model(monkeypatch, calls(call))
    res = await say(client, "move my gym to tomorrow, i didn't finish it")
    assert res["executed"] == [] and code in res["rejected"][0]["code"], res
    assert (await day(client), await day(client, TOMORROW)) == before


async def test_two_moves_in_one_reply_fill_the_last_place_once(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await add(client, "Gym", top_three=True)
    await add(client, "Read", top_three=True)
    await add(client, "Kept", TOMORROW, top_three=True)
    await add(client, "Kept too", TOMORROW, top_three=True)
    # Refs follow the snapshot: by day, starred first, then oldest.
    Model(
        monkeypatch,
        calls(
            ("task.update", {"task_ref": "t1", "date": str(TOMORROW)}),
            ("task.update", {"task_ref": "t2", "date": str(TOMORROW)}),
        ),
    )
    res = await say(client, "move gym and read to tomorrow")
    assert [e["summary"] for e in res["executed"]] == ["Updated task Gym"], res
    assert res["rejected"][0]["code"] == "rule_violation:top_three_full", res
    assert set(await starred(client, TOMORROW)) == {"Kept", "Kept too", "Gym"}
    assert await titles(client) == ["Read"]


# --- the offline mock model --------------------------------------------------------------------


async def test_mock_moves_a_task_by_weekday(client: AsyncClient) -> None:
    await onboard(client)
    friday, monday = next_weekday("fri"), next_weekday("mon")
    await add(client, "Gym", friday)
    res = await say(client, "move friday's gym task to monday")
    assert res["executed"][0]["tool"] == "task.update", res
    assert await titles(client, monday) == ["Gym"]

    res = await say(client, "move the dentist to tuesday")
    assert res["outcome"] == "clarify" and "dentist" in res["reply_text"], res


async def test_mock_reopens_a_done_task(client: AsyncClient) -> None:
    await onboard(client)
    report = await add(client, "Write report")
    await run(client, "task.complete", task_ref=report["id"])
    res = await say(client, "actually I didn't finish the report")
    assert res["executed"][0]["summary"] == "Reopened Write report", res
    assert (await find(client, "Write report"))["done"] is False
    again = await say(client, "reopen the report")
    assert again["outcome"] == "clarify", again  # nothing done by that name now

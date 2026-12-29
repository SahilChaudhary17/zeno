"""Habits end to end: every tool, its rules and undo, what the model sees, and what it may do."""

import json
import uuid
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from test_auth import signup
from test_companion import calls, say, turn
from test_tools import TODAY, TZ, day, onboard, rejected, run, undo

from app.services.day.weekdays import DAYS, from_mask, scheduled, to_mask
from app.services.sarvam import client as sarvam
from app.services.tools.handlers.habits import MAX_HABITS

YESTERDAY = TODAY - timedelta(days=1)
MONDAY = TODAY - timedelta(days=TODAY.weekday())


async def habit(client: AsyncClient, name: str = "Run", per_week: int = 4) -> dict[str, Any]:
    res = await run(client, "habit.create", name=name, target_per_week=per_week)
    assert res["outcome"] == "executed", res
    return next(h for h in (await day(client))["habits"] if h["name"] == name)


async def habits(client: AsyncClient) -> dict[str, dict[str, Any]]:
    return {h["name"]: h for h in (await day(client))["habits"]}


class Model:
    """Stands in for the chat model: records what it was shown, answers from a queue."""

    last_tools: set[str] = set()

    def __init__(self, monkeypatch: pytest.MonkeyPatch, *replies: str) -> None:
        self.replies = list(replies)
        self.prompts: list[dict[str, Any]] = []
        self.tools: list[set[str]] = []
        monkeypatch.setattr(sarvam, "complete", self.complete)

    async def complete(self, system: str, user: str, tools: list, **_: Any) -> str:
        self.prompts.append(json.loads(user))
        self.tools.append({t["function"]["name"] for t in tools})
        Model.last_tools = self.tools[-1]
        return self.replies.pop(0)

    def habits(self) -> list[dict[str, Any]]:
        return self.prompts[-1]["snapshot"]["habits"]


# --- habit.create -----------------------------------------------------------------------------


async def test_create_shows_on_the_day_with_its_target(client: AsyncClient) -> None:
    await onboard(client)
    res = await run(client, "habit.create", name="  Read  ", target_per_week=5)
    assert res["reply_text"] == "Started habit Read."
    made = (await day(client))["habits"]
    assert made == [
        {
            "id": made[0]["id"],
            "name": "Read",
            "target_per_week": 5,
            "done_dates": [],
            "streak": 0,
            "weekdays": [],
            "due": True,
        }
    ]


@pytest.mark.parametrize(
    "args",
    [
        {"name": "", "target_per_week": 3},
        {"name": "   ", "target_per_week": 3},
        {"name": "x" * 41, "target_per_week": 3},
        {"name": "Run", "target_per_week": 0},
        {"name": "Run", "target_per_week": 8},
        {"name": "Run", "target_per_week": "often"},
        {"name": "Run"},
        {"target_per_week": 3},
        {"name": "Run", "target_per_week": 3, "colour": "red"},
    ],
)
async def test_create_rejects_bad_args(client: AsyncClient, args: dict[str, Any]) -> None:
    await onboard(client)
    rejected(await run(client, "habit.create", **args), "invalid_args")
    assert (await day(client))["habits"] == []


async def test_create_accepts_the_edges(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "habit.create", name="x" * 40, target_per_week=1)
    await run(client, "habit.create", name="Daily", target_per_week=7)
    assert len((await day(client))["habits"]) == 2


async def test_create_stops_at_the_limit_and_archiving_frees_a_slot(client: AsyncClient) -> None:
    await onboard(client)
    for i in range(MAX_HABITS):
        await habit(client, f"Habit {i}", 3)
    rejected(
        await run(client, "habit.create", name="One more", target_per_week=3),
        "rule_violation:habit_limit",
    )
    first = (await day(client))["habits"][0]
    await run(client, "habit.archive", habit_ref=first["id"])
    await habit(client, "One more", 3)
    assert len((await day(client))["habits"]) == MAX_HABITS


@pytest.mark.parametrize("again", ["Run", "run", "RUN", "  run "])
async def test_create_refuses_a_name_in_use(client: AsyncClient, again: str) -> None:
    await onboard(client)
    await habit(client, "Run")
    res = await run(client, "habit.create", name=again, target_per_week=2)
    rejected(res, "rule_violation:duplicate_name")
    assert res["rejected"][0]["reason"] == f"You already have a habit called {again.strip()}"


async def test_an_archived_name_can_be_used_again(client: AsyncClient) -> None:
    await onboard(client)
    old = await habit(client, "Run")
    await run(client, "habit.archive", habit_ref=old["id"])
    new = await habit(client, "Run", 2)
    assert new["id"] != old["id"] and new["target_per_week"] == 2


async def test_undo_create_removes_it(client: AsyncClient) -> None:
    await onboard(client)
    res = await run(client, "habit.create", name="Run", target_per_week=3)
    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    assert (await day(client))["habits"] == []


# --- habit.update -----------------------------------------------------------------------------


async def test_update_renames_retargets_and_undoes(client: AsyncClient) -> None:
    await onboard(client)
    run_ = await habit(client, "Run", 4)
    await run(client, "habit.log", habit_ref=run_["id"], date=str(TODAY))

    renamed = await run(client, "habit.update", habit_ref=run_["id"], name="Morning run")
    assert renamed["reply_text"] == "Updated habit Morning run."
    retarget = await run(client, "habit.update", habit_ref=run_["id"], target_per_week=6)
    assert retarget["reply_text"] == "Updated habit Morning run."
    after = (await habits(client))["Morning run"]
    assert (after["id"], after["target_per_week"]) == (run_["id"], 6)
    assert after["done_dates"] == [str(TODAY)] and after["streak"] == 1  # ticks follow the rename

    assert (await undo(client, batch_id=retarget["batch_id"])).status_code == 200
    assert (await undo(client, batch_id=renamed["batch_id"])).status_code == 200
    back = (await habits(client))["Run"]
    assert back["target_per_week"] == 4


async def test_update_both_fields_at_once(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client, "Read", 3)
    await run(client, "habit.update", habit_ref=h["id"], name="Read fiction", target_per_week=7)
    assert (await habits(client))["Read fiction"]["target_per_week"] == 7


@pytest.mark.parametrize(
    "args",
    [
        {},
        {"name": ""},
        {"name": "x" * 41},
        {"target_per_week": 0},
        {"target_per_week": 8},
        {"name": None, "target_per_week": None},
        {"name": "Ok", "archived": True},
    ],
)
async def test_update_rejects_bad_args(client: AsyncClient, args: dict[str, Any]) -> None:
    await onboard(client)
    h = await habit(client)
    rejected(await run(client, "habit.update", habit_ref=h["id"], **args), "invalid_args")
    assert (await habits(client))["Run"]["target_per_week"] == 4


@pytest.mark.parametrize("args", [{"name": "Run"}, {"target_per_week": 4}])
async def test_update_to_the_same_values_is_no_change(
    client: AsyncClient, args: dict[str, Any]
) -> None:
    await onboard(client)
    h = await habit(client, "Run", 4)
    rejected(await run(client, "habit.update", habit_ref=h["id"], **args), "no_change")


async def test_update_refuses_another_habits_name_but_allows_a_new_case(
    client: AsyncClient,
) -> None:
    await onboard(client)
    await habit(client, "Run")
    read = await habit(client, "Read")
    rejected(
        await run(client, "habit.update", habit_ref=read["id"], name="run"),
        "rule_violation:duplicate_name",
    )
    await run(client, "habit.update", habit_ref=read["id"], name="READ")
    assert set(await habits(client)) == {"Run", "READ"}


async def test_undo_update_is_blocked_after_a_later_change(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client, "Run", 4)
    first = await run(client, "habit.update", habit_ref=h["id"], target_per_week=5)
    await run(client, "habit.update", habit_ref=h["id"], target_per_week=6)
    assert (await undo(client, batch_id=first["batch_id"])).status_code == 409
    assert (await habits(client))["Run"]["target_per_week"] == 6


# --- habit.archive ----------------------------------------------------------------------------


async def test_archive_hides_it_everywhere_and_undo_brings_back_its_ticks(
    client: AsyncClient,
) -> None:
    await onboard(client)
    h = await habit(client, "Run", 4)
    keep = await habit(client, "Read", 3)
    await run(client, "habit.log", habit_ref=h["id"], date=str(YESTERDAY))
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY))

    res = await run(client, "habit.archive", habit_ref=h["id"])
    assert res["reply_text"] == "Stopped tracking Run."
    assert set(await habits(client)) == {"Read"}
    review = (await client.get("/api/v1/pages/review")).json()
    assert [x["name"] for x in review["habits"]] == ["Read"]
    goals = (await client.get("/api/v1/pages/goals")).json()
    assert [x["name"] for x in goals["habits"]] == ["Read"]

    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    back = (await habits(client))["Run"]
    assert back["streak"] == 2  # ticks were kept while it was archived
    assert str(TODAY) in back["done_dates"]
    assert (await habits(client))["Read"]["id"] == keep["id"]


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("habit.archive", {}),
        ("habit.update", {"name": "Jog"}),
        ("habit.log", {"date": str(TODAY)}),
        ("habit.unlog", {"date": str(TODAY)}),
    ],
)
async def test_an_archived_habit_cannot_be_touched(
    client: AsyncClient, tool: str, args: dict[str, Any]
) -> None:
    await onboard(client)
    h = await habit(client)
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY))
    await run(client, "habit.archive", habit_ref=h["id"])
    rejected(await run(client, tool, habit_ref=h["id"], **args), "unknown_ref")


async def test_archive_lowers_the_days_habit_count(client: AsyncClient) -> None:
    await onboard(client)
    done = await habit(client, "Run")
    skipped = await habit(client, "Read")
    await run(client, "habit.log", habit_ref=done["id"], date=str(TODAY))
    before = (await day(client))["score"]
    await run(client, "habit.archive", habit_ref=skipped["id"])
    assert (await day(client))["score"] > before  # one of one done, not one of two


# --- habit.log / habit.unlog ------------------------------------------------------------------


async def test_log_builds_a_streak_over_days(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    for back in (2, 1, 0):
        res = await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY - timedelta(back)))
        assert res["reply_text"] == "Logged Run."
    after = (await habits(client))["Run"]
    assert after["streak"] == 3
    assert after["done_dates"] == sorted(
        str(TODAY - timedelta(b)) for b in (2, 1, 0) if TODAY - timedelta(b) >= MONDAY
    )


async def test_a_gap_resets_the_streak_and_yesterday_still_counts(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY - timedelta(3)))
    await run(client, "habit.log", habit_ref=h["id"], date=str(YESTERDAY))
    assert (await habits(client))["Run"]["streak"] == 1  # yesterday only: today is still open


async def test_log_rules(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    ref = h["id"]
    await run(client, "habit.log", habit_ref=ref, date=str(TODAY))
    rejected(
        await run(client, "habit.log", habit_ref=ref, date=str(TODAY)),
        "rule_violation:already_logged",
    )
    tomorrow = str(TODAY + timedelta(1))
    rejected(
        await run(client, "habit.log", habit_ref=ref, date=tomorrow), "rule_violation:future_date"
    )
    too_old = str(TODAY - timedelta(8))
    rejected(await run(client, "habit.log", habit_ref=ref, date=too_old), "date_out_of_window")
    rejected(await run(client, "habit.log", habit_ref=ref, date="not-a-date"), "invalid_args")
    rejected(await run(client, "habit.log", habit_ref=999_999, date=str(TODAY)), "unknown_ref")
    rejected(await run(client, "habit.log", habit_ref="abc", date=str(TODAY)), "unknown_ref")
    assert (await habits(client))["Run"]["done_dates"] == [str(TODAY)]


async def test_seven_days_back_is_the_oldest_day(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    res = await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY - timedelta(7)))
    assert res["outcome"] == "executed"


async def test_unlog_rules_and_undo_both_ways(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    ref = h["id"]
    rejected(
        await run(client, "habit.unlog", habit_ref=ref, date=str(TODAY)),
        "rule_violation:not_logged",
    )

    logged = await run(client, "habit.log", habit_ref=ref, date=str(TODAY))
    unlogged = await run(client, "habit.unlog", habit_ref=ref, date=str(TODAY))
    assert unlogged["reply_text"] == "Unticked Run."
    assert (await habits(client))["Run"]["done_dates"] == []
    # The log it made is gone, so undoing the first tick is refused rather than doubled.
    assert (await undo(client, batch_id=logged["batch_id"])).status_code == 409
    assert (await undo(client, batch_id=unlogged["batch_id"])).status_code == 200
    assert (await habits(client))["Run"]["done_dates"] == [str(TODAY)]


async def test_undo_log_unticks(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    res = await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY))
    await undo(client, batch_id=res["batch_id"])
    after = (await habits(client))["Run"]
    assert (after["done_dates"], after["streak"]) == ([], 0)


async def test_two_habits_are_logged_apart(client: AsyncClient) -> None:
    await onboard(client)
    a, b = await habit(client, "Run"), await habit(client, "Read")
    await run(client, "habit.log", habit_ref=a["id"], date=str(TODAY))
    now = await habits(client)
    assert now["Run"]["done_dates"] == [str(TODAY)] and now["Read"]["done_dates"] == []
    await run(client, "habit.log", habit_ref=b["id"], date=str(TODAY))  # no clash across habits


# --- ownership --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("habit.log", {"date": str(TODAY)}),
        ("habit.unlog", {"date": str(TODAY)}),
        ("habit.update", {"name": "Mine now"}),
        ("habit.archive", {}),
    ],
)
async def test_another_users_habit_looks_missing(
    client: AsyncClient, tool: str, args: dict[str, Any]
) -> None:
    await onboard(client)
    theirs = await habit(client)
    await run(client, "habit.log", habit_ref=theirs["id"], date=str(TODAY))
    client.cookies.clear()
    assert (await signup(client, email="other@example.com")).status_code == 201
    done = await client.post(
        "/api/v1/onboarding/complete", json={"display_name": "Kim", "timezone": TZ}
    )
    assert done.status_code == 200
    rejected(await run(client, tool, habit_ref=theirs["id"], **args), "unknown_ref")
    await habit(client, "Run")  # their name is not taken in this account


# --- the model's view and moves ---------------------------------------------------------------


async def test_snapshot_gives_the_model_progress_not_ids(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    h = await habit(client, "Run", 3)
    gone = await habit(client, "Old", 2)
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY))
    await run(client, "habit.archive", habit_ref=gone["id"])
    model = Model(monkeypatch, json.dumps({"type": "answer", "answer": "One more this week."}))

    res = await say(client, "am I on track with my run?")
    assert res["outcome"] == "answer"
    assert model.habits() == [
        {
            "ref": "h1",
            "name": "Run",
            "done_today": True,
            "target_per_week": 3,
            "weekdays": "any",
            "due_today": True,
            "done_this_week": [str(TODAY)],
            "left_this_week": 2,
            "streak_days": 1,
        }
    ]


async def test_left_this_week_never_goes_below_zero(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    h = await habit(client, "Stretch", 1)
    days_so_far = [MONDAY + timedelta(i) for i in range(TODAY.weekday() + 1)]
    for when in days_so_far:
        await run(client, "habit.log", habit_ref=h["id"], date=str(when))
    model = Model(monkeypatch, json.dumps({"type": "answer", "answer": "Done."}))
    await say(client, "how are my habits?")
    seen = model.habits()[0]
    assert seen["left_this_week"] == 0
    assert len(seen["done_this_week"]) == len(days_so_far)


async def test_the_model_is_offered_the_new_habit_tools(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await habit(client)
    model = Model(monkeypatch, calls(("habit.archive", {"habit_ref": "h1"})))
    await say(client, "remove the run habit")
    offered = model.tools[0]
    assert {"habit__create", "habit__update", "habit__archive"} <= offered

    Model(monkeypatch, calls(("habit.unlog", {"habit_ref": "h1", "date": str(TODAY)})))
    await say(client, "didn't do my run after all")
    assert "habit__unlog" in Model.last_tools  # a correction, so the AI may untick


async def test_model_archives_renames_and_retargets_by_ref(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await habit(client, "Run", 4)
    await habit(client, "Read", 3)
    Model(
        monkeypatch,
        calls(("habit.update", {"habit_ref": "h1", "name": "Jog", "target_per_week": 2})),
        calls(("habit.archive", {"habit_ref": "h2"})),
    )
    chat = str(uuid.uuid4())
    res = await turn(client, chat, "rename run to jog, twice a week")
    assert [e["tool"] for e in res["executed"]] == ["habit.update"], res
    res = await turn(client, chat, "remove the read habit")
    assert res["executed"][0]["summary"] == "Stopped tracking Read", res
    assert {n: h["target_per_week"] for n, h in (await habits(client)).items()} == {"Jog": 2}

    assert (await turn(client, chat, "undo"))["outcome"] == "executed"  # only the archive
    assert {n: h["target_per_week"] for n, h in (await habits(client)).items()} == {
        "Jog": 2,
        "Read": 3,
    }


@pytest.mark.parametrize(
    ("call", "code"),
    [
        (("habit.log", {"habit_ref": "h1", "date": str(TODAY + timedelta(1))}), "future_date"),
        (("habit.log", {"habit_ref": "t1", "date": str(TODAY)}), "unknown_ref"),
        (("habit.log", {"habit_ref": "h9", "date": str(TODAY)}), "unknown_ref"),
        (("habit.archive", {"habit_ref": 1}), "unknown_ref"),
        (("habit.update", {"habit_ref": "h1"}), "invalid_args"),
        (("habit.unlog", {"habit_ref": "h1", "date": str(TODAY)}), "not_logged"),
        (("habit.create", {"name": "Gym", "weekdays": ["mon", "mon"]}), "invalid_args"),
        (("habit.create", {"name": "Gym", "weekdays": ["mon"], "target_per_week": 2}), "mismatch"),
    ],
)
async def test_bad_model_habit_calls_change_nothing(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    call: tuple[str, dict[str, Any]],
    code: str,
) -> None:
    await onboard(client)
    h = await habit(client)
    await run(client, "task.create", title="Errands")
    await run(client, "habit.log", habit_ref=h["id"], date=str(YESTERDAY))
    Model(monkeypatch, calls(call))
    res = await say(client, "remove the old habit, did my run")
    assert res["executed"] == [] and code in res["rejected"][0]["code"], res
    after = (await habits(client))["Run"]
    assert after["target_per_week"] == 4 and after["streak"] == 1


async def test_model_cannot_tick_the_same_day_twice_in_one_reply(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await habit(client)
    tick = ("habit.log", {"habit_ref": "h1", "date": str(TODAY)})
    Model(monkeypatch, calls(tick, tick))
    res = await say(client, "did my run, did my run")
    assert len(res["executed"]) == 1 and res["rejected"][0]["code"] == "duplicate", res


# --- the offline mock model understands the everyday phrasings --------------------------------


async def test_mock_phrasings_for_habits(client: AsyncClient) -> None:
    await onboard(client)
    await habit(client, "Yoga", 3)
    await habit(client, "Meditation", 5)

    res = await say(client, "done with yoga")
    assert res["executed"][0]["summary"] == "Logged Yoga", res
    again = await say(client, "done with yoga")
    assert again["rejected"][0]["code"] == "rule_violation:already_logged", again

    res = await say(client, "make yoga 5 days a week")
    assert res["executed"][0]["tool"] == "habit.update", res
    res = await say(client, "rename yoga to evening yoga")
    assert res["executed"][0]["summary"] == "Updated habit Evening yoga", res
    res = await say(client, "stop tracking meditation")
    assert res["executed"][0]["summary"] == "Stopped tracking Meditation", res

    left = await habits(client)
    assert set(left) == {"Evening yoga"}
    assert left["Evening yoga"]["target_per_week"] == 5


async def test_mock_asks_when_the_habit_is_unknown(client: AsyncClient) -> None:
    await onboard(client)
    await habit(client, "Yoga")
    res = await say(client, "stop tracking swimming")
    assert res["outcome"] == "clarify" and res["executed"] == [], res
    assert "swimming" in res["reply_text"]


# --- weekdays ---------------------------------------------------------------------------------


def wd(when: Any) -> str:
    return DAYS[when.weekday()]


def test_weekday_masks_round_trip() -> None:
    assert from_mask(to_mask(["fri", "mon", "wed"])) == ["mon", "wed", "fri"]
    assert to_mask([]) is None and to_mask(list(DAYS)) is None  # any day either way
    assert from_mask(None) == []
    monday = MONDAY
    assert scheduled(to_mask(["mon"]), monday) and not scheduled(to_mask(["tue"]), monday)
    assert all(scheduled(None, monday + timedelta(i)) for i in range(7))


async def test_create_with_weekdays_sets_the_target(client: AsyncClient) -> None:
    await onboard(client)
    res = await run(client, "habit.create", name="Gym", weekdays=["fri", "mon", "wed"])
    assert res["outcome"] == "executed", res
    gym = (await habits(client))["Gym"]
    assert (gym["weekdays"], gym["target_per_week"]) == (["mon", "wed", "fri"], 3)
    await run(client, "habit.create", name="Swim", weekdays=["tue", "sat"], target_per_week=2)
    assert (await habits(client))["Swim"]["weekdays"] == ["tue", "sat"]


async def test_all_seven_days_or_none_means_any_day(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "habit.create", name="Floss", weekdays=list(DAYS))
    await run(client, "habit.create", name="Walk", weekdays=[], target_per_week=3)
    now = await habits(client)
    assert (now["Floss"]["weekdays"], now["Floss"]["target_per_week"]) == ([], 7)
    assert (now["Walk"]["weekdays"], now["Walk"]["target_per_week"]) == ([], 3)
    assert now["Floss"]["due"] and now["Walk"]["due"]


@pytest.mark.parametrize(
    "args",
    [
        {"weekdays": ["mon", "mon"]},
        {"weekdays": ["funday"]},
        {"weekdays": ["Monday"]},
        {"weekdays": [0, 2]},
        {"weekdays": [*DAYS, "mon"]},
        {"weekdays": []},
        {"weekdays": "mon"},
    ],
)
async def test_create_rejects_bad_weekdays(client: AsyncClient, args: dict[str, Any]) -> None:
    await onboard(client)
    rejected(await run(client, "habit.create", name="Gym", **args), "invalid_args")


@pytest.mark.parametrize(("days", "target"), [(["mon", "thu"], 3), (["mon"], 7), (list(DAYS), 5)])
async def test_create_refuses_weekdays_that_disagree_with_the_target(
    client: AsyncClient, days: list[str], target: int
) -> None:
    await onboard(client)
    res = await run(client, "habit.create", name="Gym", weekdays=days, target_per_week=target)
    rejected(res, "rule_violation:weekdays_mismatch")
    assert res["rejected"][0]["reason"].startswith(f"Pick {target} weekday")


async def test_update_sets_changes_and_clears_weekdays(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client, "Gym", 4)
    ref = h["id"]
    set_days = await run(client, "habit.update", habit_ref=ref, weekdays=["tue", "thu"])
    gym = (await habits(client))["Gym"]
    assert (gym["weekdays"], gym["target_per_week"]) == (["tue", "thu"], 2)

    await run(client, "habit.update", habit_ref=ref, weekdays=["mon", "wed", "fri"])
    assert (await habits(client))["Gym"]["target_per_week"] == 3

    cleared = await run(client, "habit.update", habit_ref=ref, weekdays=[])
    gym = (await habits(client))["Gym"]
    assert (gym["weekdays"], gym["target_per_week"]) == ([], 3)  # the target stays

    await undo(client, batch_id=cleared["batch_id"])
    assert (await habits(client))["Gym"]["weekdays"] == ["mon", "wed", "fri"]
    rejected(
        await run(client, "habit.update", habit_ref=ref, weekdays=["fri", "wed", "mon"]),
        "no_change",
    )
    assert set_days["outcome"] == "executed"


async def test_update_target_on_a_scheduled_habit(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "habit.create", name="Gym", weekdays=["mon", "thu"])
    ref = (await habits(client))["Gym"]["id"]
    rejected(
        await run(client, "habit.update", habit_ref=ref, target_per_week=3),
        "rule_violation:weekdays_mismatch",
    )
    rejected(await run(client, "habit.update", habit_ref=ref, target_per_week=2), "no_change")
    both = await run(
        client, "habit.update", habit_ref=ref, target_per_week=3, weekdays=["mon", "wed", "fri"]
    )
    assert both["outcome"] == "executed"
    await run(client, "habit.update", habit_ref=ref, target_per_week=7)  # every day: no schedule
    gym = (await habits(client))["Gym"]
    assert (gym["weekdays"], gym["target_per_week"]) == ([], 7)
    await run(client, "habit.update", habit_ref=ref, weekdays=[], target_per_week=2)
    assert (await habits(client))["Gym"]["target_per_week"] == 2


async def test_a_habit_off_today_is_not_due_and_does_not_lower_the_score(
    client: AsyncClient,
) -> None:
    await onboard(client)
    done = await habit(client, "Run")
    await run(client, "habit.log", habit_ref=done["id"], date=str(TODAY))
    alone = (await day(client))["score"]
    off = wd(TODAY + timedelta(1))
    await run(client, "habit.create", name="Gym", weekdays=[off])
    gym = (await habits(client))["Gym"]
    assert gym["due"] is False
    assert (await day(client))["score"] == alone  # one of one, not one of two

    await run(client, "habit.log", habit_ref=gym["id"], date=str(TODAY))  # done anyway
    assert (await day(client))["score"] == alone  # two of two
    tomorrow = await day(client, TODAY + timedelta(1))
    assert next(h for h in tomorrow["habits"] if h["name"] == "Gym")["due"] is True


async def test_streak_skips_days_off(client: AsyncClient) -> None:
    await onboard(client)
    two_ago, yesterday = TODAY - timedelta(2), YESTERDAY
    await run(client, "habit.create", name="Gym", weekdays=[wd(two_ago), wd(TODAY)])
    ref = (await habits(client))["Gym"]["id"]
    await run(client, "habit.log", habit_ref=ref, date=str(two_ago))
    assert (await habits(client))["Gym"]["streak"] == 1  # today is still open
    await run(client, "habit.log", habit_ref=ref, date=str(TODAY))
    assert (await habits(client))["Gym"]["streak"] == 2  # yesterday was a day off
    await run(client, "habit.log", habit_ref=ref, date=str(yesterday))  # a tick on a day off
    gym = (await habits(client))["Gym"]
    assert gym["streak"] == 2  # neither counts nor breaks
    assert str(yesterday) in gym["done_dates"] or yesterday < MONDAY


async def test_a_missed_scheduled_day_breaks_the_streak(client: AsyncClient) -> None:
    await onboard(client)
    three_ago = TODAY - timedelta(3)
    await run(
        client, "habit.create", name="Gym", weekdays=[wd(three_ago), wd(YESTERDAY), wd(TODAY)]
    )
    ref = (await habits(client))["Gym"]["id"]
    await run(client, "habit.log", habit_ref=ref, date=str(three_ago))
    await run(client, "habit.log", habit_ref=ref, date=str(TODAY))
    assert (await habits(client))["Gym"]["streak"] == 1


async def test_any_day_streak_is_unchanged(client: AsyncClient) -> None:
    await onboard(client)
    h = await habit(client)
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY - timedelta(2)))
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY))
    assert (await habits(client))["Run"]["streak"] == 1  # yesterday was missed


async def test_the_model_sees_weekdays_and_makes_scheduled_habits(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    off = wd(TODAY + timedelta(1))
    await run(client, "habit.create", name="Gym", weekdays=[off])
    model = Model(
        monkeypatch,
        calls(("habit.create", {"name": "Swim", "weekdays": ["mon", "thu"]})),
    )
    res = await say(client, "add a swim habit on mondays and thursdays")
    assert res["executed"][0]["summary"] == "Started habit Swim", res
    seen = model.habits()[0]
    assert (seen["weekdays"], seen["due_today"], seen["target_per_week"]) == ([off], False, 1)
    swim = (await habits(client))["Swim"]
    assert (swim["weekdays"], swim["target_per_week"]) == (["mon", "thu"], 2)


# --- the AI can untick --------------------------------------------------------------------------


async def test_the_model_unticks_a_day_and_it_can_be_undone(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    h = await habit(client)
    await run(client, "habit.log", habit_ref=h["id"], date=str(TODAY))
    await run(client, "habit.log", habit_ref=h["id"], date=str(YESTERDAY))
    Model(
        monkeypatch,
        calls(("habit.unlog", {"habit_ref": "h1", "date": str(TODAY)})),
    )
    chat = str(uuid.uuid4())
    res = await turn(client, chat, "I didn't actually run today")
    assert res["executed"][0]["summary"] == "Unticked Run", res
    after = (await habits(client))["Run"]
    assert str(TODAY) not in after["done_dates"] and after["streak"] == 1
    assert (await turn(client, chat, "undo"))["outcome"] == "executed"
    assert str(TODAY) in (await habits(client))["Run"]["done_dates"]


async def test_the_model_cannot_untick_a_day_never_ticked_or_a_day_to_come(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await habit(client)
    Model(
        monkeypatch,
        calls(("habit.unlog", {"habit_ref": "h1", "date": str(TODAY)})),
        calls(("habit.unlog", {"habit_ref": "h1", "date": str(TODAY - timedelta(9))})),
    )
    res = await say(client, "untick my run")
    assert res["rejected"][0]["code"] == "rule_violation:not_logged", res
    res = await say(client, "untick my run")
    assert res["rejected"][0]["code"] == "date_out_of_window", res


async def test_mock_phrasings_for_untick_and_weekdays(client: AsyncClient) -> None:
    await onboard(client)
    yoga = await habit(client, "Yoga", 3)
    await habit(client, "Gym", 2)
    await run(client, "habit.log", habit_ref=yoga["id"], date=str(TODAY))

    res = await say(client, "untick yoga")
    assert res["executed"][0]["summary"] == "Unticked Yoga", res
    await run(client, "habit.log", habit_ref=yoga["id"], date=str(TODAY))
    res = await say(client, "I didn't do yoga after all")
    assert res["executed"][0]["tool"] == "habit.unlog", res
    res = await say(client, "untick yoga")
    assert res["rejected"][0]["code"] == "rule_violation:not_logged", res

    res = await say(client, "gym on mondays and thursdays")
    assert res["executed"][0]["tool"] == "habit.update", res
    gym = (await habits(client))["Gym"]
    assert (gym["weekdays"], gym["target_per_week"]) == (["mon", "thu"], 2)

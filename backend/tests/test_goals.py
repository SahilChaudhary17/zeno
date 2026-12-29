"""Goals and trips end to end: completing is not deleting. Every tool, its rules and undo, what
the pages show, what the model sees, and what it may do."""

import json
import uuid
from datetime import timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from test_companion import calls, say, turn
from test_habits import Model
from test_planner import page
from test_tools import TODAY, onboard, rejected, run, undo

from app.services.sarvam import client as sarvam
from app.services.tools.handlers.goals import MAX_GOALS

YESTERDAY = TODAY - timedelta(days=1)
TOMORROW = TODAY + timedelta(days=1)
WEEK = f"?start={TODAY}&end={TODAY + timedelta(days=6)}"


async def goal(client: AsyncClient, name: str = "Run a marathon", **args: Any) -> dict[str, Any]:
    res = await run(client, "goal.create", name=name, **args)
    assert res["outcome"] == "executed", res
    return await find_goal(client, name)


async def find_goal(client: AsyncClient, name: str) -> dict[str, Any]:
    return next(g for g in (await page(client, "goals"))["goals"] if g["name"] == name)


async def trip(client: AsyncClient, title: str = "Goa", when: Any = TOMORROW) -> dict[str, Any]:
    res = await run(client, "event.create", title=title, date=str(when), kind="trip")
    assert res["outcome"] == "executed", res
    return next(t for t in (await page(client, "goals"))["trips"] if t["title"] == title)


def seen(model: Model, key: str) -> list[dict[str, Any]]:
    return model.prompts[-1]["snapshot"][key]


# --- goal.complete / goal.reopen --------------------------------------------------------------


async def test_complete_keeps_the_goal_at_the_summit_and_undo_reopens_it(
    client: AsyncClient,
) -> None:
    await onboard(client)
    g = await goal(client, target_date=str(TODAY + timedelta(days=30)), first_step="Run 5 km")
    assert (g["completed_on"], g["percent"], g["days_left"]) == (None, 0, 30)

    res = await run(client, "goal.complete", goal_ref=g["id"])
    assert res["reply_text"] == f"Completed goal Run a marathon on {TODAY}.", res
    done = await find_goal(client, "Run a marathon")
    assert (done["completed_on"], done["percent"], done["days_left"]) == (str(TODAY), 100, None)
    assert len(done["milestones"]) == 1  # nothing deleted

    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    assert (await find_goal(client, "Run a marathon"))["completed_on"] is None


async def test_complete_takes_a_past_day_and_a_new_day_moves_it(client: AsyncClient) -> None:
    await onboard(client)
    g = await goal(client)
    await run(client, "goal.complete", goal_ref=g["id"], date=str(YESTERDAY))
    assert (await find_goal(client, g["name"]))["completed_on"] == str(YESTERDAY)
    rejected(
        await run(client, "goal.complete", goal_ref=g["id"], date=str(YESTERDAY)),
        "rule_violation:no_change",
    )
    await run(client, "goal.complete", goal_ref=g["id"])
    assert (await find_goal(client, g["name"]))["completed_on"] == str(TODAY)


async def test_complete_refuses_a_day_to_come(client: AsyncClient) -> None:
    await onboard(client)
    g = await goal(client)
    rejected(
        await run(client, "goal.complete", goal_ref=g["id"], date=str(TOMORROW)),
        "rule_violation:future_date",
    )


async def test_reopen_needs_a_completed_goal(client: AsyncClient) -> None:
    await onboard(client)
    g = await goal(client)
    rejected(await run(client, "goal.reopen", goal_ref=g["id"]), "rule_violation:no_change")
    await run(client, "goal.complete", goal_ref=g["id"])
    res = await run(client, "goal.reopen", goal_ref=g["id"])
    assert res["reply_text"] == "Reopened goal Run a marathon.", res
    assert (await find_goal(client, g["name"]))["completed_on"] is None


async def test_completed_goals_leave_the_limit_but_reopening_respects_it(
    client: AsyncClient,
) -> None:
    await onboard(client)
    first = await goal(client, "Goal 0")
    for i in range(1, MAX_GOALS):
        await goal(client, f"Goal {i}")
    rejected(await run(client, "goal.create", name="One more"), "rule_violation:goal_limit")

    done = await run(client, "goal.complete", goal_ref=first["id"])
    await goal(client, "One more")  # the reached goal no longer counts
    rejected(await run(client, "goal.reopen", goal_ref=first["id"]), "rule_violation:goal_limit")
    res = await undo(client, batch_id=done["batch_id"])
    assert res.status_code == 409, res.text
    assert (await find_goal(client, "Goal 0"))["completed_on"] == str(TODAY)


async def test_the_page_lists_open_goals_first_then_the_latest_reached(
    client: AsyncClient,
) -> None:
    await onboard(client)
    old = await goal(client, "Old win")
    new = await goal(client, "New win")
    await goal(client, "Still climbing")
    await run(client, "goal.complete", goal_ref=old["id"], date=str(YESTERDAY))
    await run(client, "goal.complete", goal_ref=new["id"])
    names = [g["name"] for g in (await page(client, "goals"))["goals"]]
    assert names == ["Still climbing", "New win", "Old win"]


async def test_reached_goals_leave_next_steps_and_the_review(client: AsyncClient) -> None:
    await onboard(client)
    g = await goal(client, first_step="Run 5 km")
    await run(client, "goal.complete", goal_ref=g["id"])
    assert (await page(client, "calendar", WEEK))["next_steps"] == []
    assert (await page(client, "review"))["goals"] == []


# --- trip.complete / trip.reopen --------------------------------------------------------------


async def test_trip_complete_moves_it_to_completed_and_undo_brings_it_back(
    client: AsyncClient,
) -> None:
    await onboard(client)
    t = await trip(client, when=YESTERDAY)  # just back: still listed until marked done
    res = await run(client, "trip.complete", event_ref=t["id"])
    assert res["reply_text"] == f"Completed trip Goa on {TODAY}.", res
    data = await page(client, "goals")
    assert data["trips"] == []
    assert [(x["title"], x["completed_on"]) for x in data["completed_trips"]] == [
        ("Goa", str(TODAY))
    ]

    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    data = await page(client, "goals")
    assert ([x["title"] for x in data["trips"]], data["completed_trips"]) == (["Goa"], [])


async def test_trip_complete_rules(client: AsyncClient) -> None:
    await onboard(client)
    t = await trip(client, when=TODAY)
    rejected(
        await run(client, "trip.complete", event_ref=t["id"], date=str(TOMORROW)),
        "rule_violation:future_date",
    )
    rejected(
        await run(client, "trip.complete", event_ref=t["id"], date=str(YESTERDAY)),
        "rule_violation:bad_range",
    )
    rejected(await run(client, "trip.reopen", event_ref=t["id"]), "rule_violation:no_change")
    await run(client, "trip.complete", event_ref=t["id"])
    rejected(await run(client, "trip.complete", event_ref=t["id"]), "rule_violation:no_change")
    assert (await run(client, "trip.reopen", event_ref=t["id"]))["outcome"] == "executed"

    meeting = await run(client, "event.create", title="Dentist", date=str(TODAY), kind="other")
    assert meeting["outcome"] == "executed"
    events = (await page(client, "calendar", WEEK))["events"]
    dentist = next(e for e in events if e["title"] == "Dentist")
    rejected(
        await run(client, "trip.complete", event_ref=dentist["id"]), "rule_violation:not_a_trip"
    )


# --- the model's view and moves ---------------------------------------------------------------


async def test_snapshot_shows_goals_and_trips_with_completion(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    reached = await goal(client, "Learn to swim")
    await goal(client, "Run a marathon", target_date=str(TODAY + timedelta(days=60)))
    await run(client, "goal.complete", goal_ref=reached["id"])
    back = await trip(client, "Goa", YESTERDAY)
    await trip(client, "Paris", TOMORROW)
    await run(client, "trip.complete", event_ref=back["id"])
    model = Model(monkeypatch, json.dumps({"type": "answer", "answer": "Two."}))

    await say(client, "how are my goals going?")
    goals = {g["name"]: g for g in seen(model, "goals")}
    assert goals["Learn to swim"]["completed_on"] == str(TODAY)
    assert goals["Run a marathon"]["completed_on"] is None
    assert goals["Run a marathon"]["target_date"] == str(TODAY + timedelta(days=60))
    trips = {t["title"]: t["completed_on"] for t in seen(model, "trips")}
    assert trips == {"Goa": str(TODAY), "Paris": None}


async def test_the_model_is_offered_complete_and_not_only_delete(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await goal(client)
    model = Model(
        monkeypatch,
        calls(("goal.complete", {"goal_ref": "g1"})),
        calls(("goal.reopen", {"goal_ref": "g1"})),
    )
    await say(client, "mark my marathon goal as successfully completed")
    assert "goal__complete" in model.tools[0]
    await say(client, "please remove the marathon goal")
    # Wherever delete is offered, so is complete: the model can tell the two apart.
    assert {"goal__create", "goal__update", "goal__complete", "goal__delete"} <= model.tools[1]

    await trip(client, "Goa", YESTERDAY)
    model = Model(
        monkeypatch,
        calls(("trip.complete", {"event_ref": "e1"})),
        calls(("trip.reopen", {"event_ref": "e1"})),
    )
    await say(client, "back from the Goa trip")
    assert "trip__complete" in model.tools[0]
    await say(client, "cancel the Goa trip")
    assert {"trip__complete", "event__create", "event__update", "event__delete"} <= model.tools[1]


async def test_mock_model_completes_a_goal_instead_of_deleting_it(client: AsyncClient) -> None:
    await onboard(client)
    await goal(client, "Run a marathon")
    chat = str(uuid.uuid4())
    res = await turn(client, chat, "mark my marathon goal as successfully completed")
    assert [e["tool"] for e in res["executed"]] == ["goal.complete"], res
    g = await find_goal(client, "Run a marathon")
    assert g["completed_on"] == str(TODAY)

    res = await turn(client, chat, "reopen the marathon goal")
    assert [e["tool"] for e in res["executed"]] == ["goal.reopen"], res
    res = await turn(client, chat, "delete the marathon goal")
    assert [e["tool"] for e in res["executed"]] == ["goal.delete"], res
    assert (await page(client, "goals"))["goals"] == []


async def test_mock_model_completes_a_trip(client: AsyncClient) -> None:
    await onboard(client)
    await trip(client, "Goa", YESTERDAY)
    res = await say(client, "back from the Goa trip")
    assert [e["tool"] for e in res["executed"]] == ["trip.complete"], res
    assert [t["title"] for t in (await page(client, "goals"))["completed_trips"]] == ["Goa"]


# --- questions about goals reach the model ----------------------------------------------------


def triage_as(monkeypatch: pytest.MonkeyPatch, **scores: float) -> None:
    """What Prism said about the message: every intent and topic low unless given."""
    keys = [*sarvam.INTENT_QUESTIONS, *sarvam.TOPIC_QUESTIONS]

    async def fake(text: str) -> dict[str, float]:
        return dict.fromkeys(keys, 0.02) | scores

    monkeypatch.setattr(sarvam, "triage", fake)


async def test_a_goals_question_is_answered_even_when_triage_leans_unsupported(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Prism once scored "What are my goals?" 0.22 unsupported and under that for every intent,
    while sure of the topic: the user was told it was outside what Zeno can do."""
    await onboard(client)
    g = await goal(client, "Run a marathon", first_step="Run 10 km")
    await run(client, "milestone.add", goal_ref=g["id"], title="Run 21 km")
    await run(client, "milestone.set_done", milestone_ref=g["milestones"][0]["id"], done=True)
    triage_as(monkeypatch, unsupported=0.22, topic_tasks=0.89)
    model = Model(monkeypatch, json.dumps({"type": "answer", "answer": "Run a marathon, halfway."}))

    res = await say(client, "What are my goals?")
    assert (res["outcome"], res["reply_text"]) == ("answer", "Run a marathon, halfway."), res
    (seen_goal,) = seen(model, "goals")
    assert (seen_goal["percent"], seen_goal["steps_done"]) == (50, 1)
    assert [s["title"] for s in seen_goal["open_steps"]] == ["Run 21 km"]


async def test_a_request_with_no_planner_topic_is_still_refused_without_the_model(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    triage_as(monkeypatch, unsupported=0.95, topic_schedule=0.2)
    model = Model(monkeypatch)  # no replies queued: asking it would fail the test
    res = await say(client, "Can you book me a flight to Goa?")
    assert res["outcome"] == "unsupported", res
    assert "goals, trips" in res["reply_text"]
    assert model.prompts == []

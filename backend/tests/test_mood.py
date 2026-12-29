"""Mood end to end: setting, replacing and clearing a day's mood, undo, the pages that show it,
what the model sees, and what it may do."""

import json
import uuid
from datetime import timedelta
from typing import Any

import pytest
from conftest import Sessions
from httpx import AsyncClient
from sqlalchemy import func, select
from test_auth import signup
from test_companion import calls, say, turn
from test_habits import Model
from test_tools import TODAY, TZ, day, onboard, rejected, run, undo

from app.orm.models import Day

YESTERDAY = TODAY - timedelta(days=1)
MOODS = ["rough", "low", "okay", "good"]


async def mood_of(client: AsyncClient, when: Any = TODAY) -> str | None:
    return (await day(client, when))["mood"]


async def history(client: AsyncClient) -> dict[str, str | None]:
    return {h["date"]: h["mood"] for h in (await day(client))["history"]}


# --- mood.set ---------------------------------------------------------------------------------


@pytest.mark.parametrize("value", MOODS)
async def test_set_each_mood(client: AsyncClient, value: str) -> None:
    await onboard(client)
    res = await run(client, "mood.set", value=value, date=str(TODAY))
    assert res["reply_text"] == f"Mood noted: {value}."
    assert await mood_of(client) == value
    assert (await history(client))[str(TODAY)] == value


async def test_replace_and_undo_back_to_the_first(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    await run(client, "mood.set", value="good", date=str(TODAY))
    second = await run(client, "mood.set", value="low", date=str(TODAY))
    assert await mood_of(client) == "low"
    async with db() as session:  # one row per day, however often it changes
        assert await session.scalar(select(func.count()).select_from(Day)) == 1
    assert (await undo(client, batch_id=second["batch_id"])).status_code == 200
    assert await mood_of(client) == "good"


async def test_undo_the_first_mood_clears_it(client: AsyncClient) -> None:
    await onboard(client)
    first = await run(client, "mood.set", value="okay", date=str(TODAY))
    assert (await undo(client, batch_id=first["batch_id"])).status_code == 200
    assert await mood_of(client) is None


async def test_undo_the_first_mood_is_blocked_after_a_change(client: AsyncClient) -> None:
    await onboard(client)
    first = await run(client, "mood.set", value="okay", date=str(TODAY))
    await run(client, "mood.set", value="rough", date=str(TODAY))
    assert (await undo(client, batch_id=first["batch_id"])).status_code == 409
    assert await mood_of(client) == "rough"


async def test_the_same_mood_again_is_no_change(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "mood.set", value="good", date=str(TODAY))
    res = await run(client, "mood.set", value="good", date=str(TODAY))
    rejected(res, "no_change")
    assert res["rejected"][0]["reason"] == "That day is already marked good"


@pytest.mark.parametrize(
    "args",
    [
        {"value": "great", "date": str(TODAY)},
        {"value": "Good", "date": str(TODAY)},
        {"value": "", "date": str(TODAY)},
        {"value": None, "date": str(TODAY)},
        {"value": 3, "date": str(TODAY)},
        {"value": "good"},
        {"date": str(TODAY)},
        {"value": "good", "date": "yesterday"},
        {"value": "good", "date": str(TODAY), "note": "long day"},
    ],
)
async def test_set_rejects_bad_args(client: AsyncClient, args: dict[str, Any]) -> None:
    await onboard(client)
    rejected(await run(client, "mood.set", **args), "invalid_args")
    assert await mood_of(client) is None


async def test_set_date_rules(client: AsyncClient) -> None:
    await onboard(client)
    tomorrow = str(TODAY + timedelta(1))
    rejected(
        await run(client, "mood.set", value="good", date=tomorrow), "rule_violation:future_date"
    )
    too_old = str(TODAY - timedelta(8))
    rejected(await run(client, "mood.set", value="good", date=too_old), "date_out_of_window")
    oldest = TODAY - timedelta(7)
    assert (await run(client, "mood.set", value="low", date=str(oldest)))["outcome"] == "executed"
    assert await mood_of(client, oldest) == "low"


async def test_an_earlier_day_keeps_its_own_mood(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "mood.set", value="rough", date=str(YESTERDAY))
    await run(client, "mood.set", value="good", date=str(TODAY))
    seen = await history(client)
    assert (seen[str(YESTERDAY)], seen[str(TODAY)]) == ("rough", "good")
    assert await mood_of(client, YESTERDAY) == "rough"


# --- mood.clear -------------------------------------------------------------------------------


async def test_clear_and_undo(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "mood.set", value="low", date=str(TODAY))
    res = await run(client, "mood.clear", date=str(TODAY))
    assert res["reply_text"] == f"Cleared the mood for {TODAY}."
    assert await mood_of(client) is None
    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    assert await mood_of(client) == "low"


async def test_clear_rules(client: AsyncClient) -> None:
    await onboard(client)
    rejected(await run(client, "mood.clear", date=str(TODAY)), "rule_violation:not_set")
    await run(client, "mood.set", value="okay", date=str(TODAY))
    await run(client, "mood.clear", date=str(TODAY))
    rejected(await run(client, "mood.clear", date=str(TODAY)), "rule_violation:not_set")
    tomorrow = str(TODAY + timedelta(1))
    rejected(await run(client, "mood.clear", date=tomorrow), "rule_violation:future_date")
    old = str(TODAY - timedelta(8))
    rejected(await run(client, "mood.clear", date=old), "date_out_of_window")
    rejected(await run(client, "mood.clear"), "invalid_args")
    rejected(await run(client, "mood.clear", date=str(TODAY), value="okay"), "invalid_args")


async def test_clear_touches_only_that_day(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "mood.set", value="rough", date=str(YESTERDAY))
    await run(client, "mood.set", value="good", date=str(TODAY))
    await run(client, "mood.clear", date=str(YESTERDAY))
    seen = await history(client)
    assert (seen[str(YESTERDAY)], seen[str(TODAY)]) == (None, "good")


async def test_a_cleared_day_can_get_a_mood_again(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "mood.set", value="good", date=str(TODAY))
    await run(client, "mood.clear", date=str(TODAY))
    again = await run(client, "mood.set", value="okay", date=str(TODAY))
    assert again["outcome"] == "executed" and await mood_of(client) == "okay"
    await undo(client, batch_id=again["batch_id"])
    assert await mood_of(client) is None


# --- the pages that show moods ----------------------------------------------------------------


async def test_journal_and_review_show_moods_and_leave_out_cleared_days(
    client: AsyncClient,
) -> None:
    await onboard(client)
    await run(client, "mood.set", value="rough", date=str(YESTERDAY))
    await run(client, "mood.set", value="good", date=str(TODAY))
    await run(client, "mood.clear", date=str(YESTERDAY))
    journal = (await client.get("/api/v1/pages/journal")).json()
    assert journal["moods"] == [{"date": str(TODAY), "mood": "good"}]
    review = (await client.get("/api/v1/pages/review")).json()
    assert review["moods"] == {str(TODAY): "good"}


async def test_moods_belong_to_their_account(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "mood.set", value="rough", date=str(TODAY))
    client.cookies.clear()
    assert (await signup(client, email="other@example.com")).status_code == 201
    done = await client.post(
        "/api/v1/onboarding/complete", json={"display_name": "Kim", "timezone": TZ}
    )
    assert done.status_code == 200
    assert await mood_of(client) is None
    rejected(await run(client, "mood.clear", date=str(TODAY)), "rule_violation:not_set")
    await run(client, "mood.set", value="good", date=str(TODAY))
    assert await mood_of(client) == "good"


# --- the model's view and moves ---------------------------------------------------------------


def answer(text: str) -> str:
    return json.dumps({"type": "answer", "answer": text})


async def test_the_model_sees_the_last_seven_days(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await run(client, "mood.set", value="rough", date=str(TODAY - timedelta(6)))
    await run(client, "mood.set", value="good", date=str(TODAY))
    model = Model(monkeypatch, answer("Mostly good."))
    res = await say(client, "how have I been feeling this week?")
    assert res["outcome"] == "answer" and res["executed"] == []
    moods = model.prompts[0]["snapshot"]["moods"]
    assert list(moods) == [str(TODAY - timedelta(back)) for back in range(6, -1, -1)]
    assert moods[str(TODAY - timedelta(6))] == "rough" and moods[str(TODAY)] == "good"
    assert all(
        v is None for k, v in moods.items() if k not in (str(TODAY), str(TODAY - timedelta(6)))
    )


async def test_the_model_is_offered_both_mood_tools(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    model = Model(monkeypatch, calls(("mood.set", {"value": "good", "date": str(TODAY)})))
    await say(client, "feeling good today")
    assert {"mood__set", "mood__clear"} <= model.tools[0]


async def test_the_model_sets_two_days_in_one_reply_and_undo_takes_both(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    Model(
        monkeypatch,
        calls(
            ("mood.set", {"value": "rough", "date": str(YESTERDAY)}),
            ("mood.set", {"value": "good", "date": str(TODAY)}),
        ),
    )
    chat = str(uuid.uuid4())
    res = await turn(client, chat, "yesterday was awful but I feel great today")
    assert [e["summary"] for e in res["executed"]] == ["Mood noted: rough", "Mood noted: good"]
    assert (await turn(client, chat, "undo"))["outcome"] == "executed"
    seen = await history(client)
    assert (seen[str(YESTERDAY)], seen[str(TODAY)]) == (None, None)


async def test_the_model_clears_a_mood(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await run(client, "mood.set", value="low", date=str(TODAY))
    Model(monkeypatch, calls(("mood.clear", {"date": str(TODAY)})))
    res = await say(client, "remove my mood for today, I logged it by mistake")
    assert res["executed"][0]["tool"] == "mood.clear", res
    assert await mood_of(client) is None


@pytest.mark.parametrize(
    ("call", "code"),
    [
        (("mood.set", {"value": "good", "date": str(TODAY)}), "no_change"),
        (("mood.set", {"value": "great", "date": str(TODAY)}), "invalid_args"),
        (("mood.set", {"value": "low", "date": str(TODAY + timedelta(1))}), "future_date"),
        (("mood.set", {"value": "low", "date": str(TODAY - timedelta(30))}), "date_out_of_window"),
        (("mood.clear", {"date": str(YESTERDAY)}), "not_set"),
    ],
)
async def test_bad_model_mood_calls_change_nothing(
    client: AsyncClient,
    monkeypatch: pytest.MonkeyPatch,
    call: tuple[str, dict[str, Any]],
    code: str,
) -> None:
    await onboard(client)
    await run(client, "mood.set", value="good", date=str(TODAY))
    Model(monkeypatch, calls(call))
    res = await say(client, "feeling good, clear my mood")
    assert res["executed"] == [] and code in res["rejected"][0]["code"], res
    assert await mood_of(client) == "good"
    assert (await history(client))[str(YESTERDAY)] is None


# --- the offline mock model understands the everyday phrasings --------------------------------


@pytest.mark.parametrize(
    ("said", "when", "value"),
    [
        ("feeling good", TODAY, "good"),
        ("I'm feeling ok", TODAY, "okay"),
        ("feeling down", TODAY, "low"),
        ("today was great", TODAY, "good"),
        ("the day was fine", TODAY, "okay"),
        ("yesterday was rough", YESTERDAY, "rough"),
        ("felt awful yesterday", YESTERDAY, "rough"),
    ],
)
async def test_mock_mood_phrasings(client: AsyncClient, said: str, when: Any, value: str) -> None:
    await onboard(client)
    res = await say(client, said)
    assert res["executed"][0]["tool"] == "mood.set", res
    assert await mood_of(client, when) == value


async def test_mock_clears_and_repeats_are_refused(client: AsyncClient) -> None:
    await onboard(client)
    await say(client, "feeling low")
    again = await say(client, "feeling low")
    assert again["rejected"][0]["code"] == "no_change", again
    res = await say(client, "clear my mood")
    assert res["executed"][0]["tool"] == "mood.clear", res
    assert await mood_of(client) is None
    nothing = await say(client, "clear my mood")
    assert nothing["rejected"][0]["code"] == "rule_violation:not_set", nothing

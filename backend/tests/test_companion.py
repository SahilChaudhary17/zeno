import json
import uuid
from datetime import date, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from conftest import Sessions, wav
from httpx import AsyncClient
from sqlalchemy import select, update
from test_auth import PASSWORD
from test_tools import day, onboard, run, undo

from app.configs.settings import get_settings
from app.custom_types.companion import model_turn
from app.orm.models import CompanionSession, CompanionTurn, Expense, SarvamUsage
from app.services.companion import orchestrator, prompt_builder
from app.services.sarvam import client as sarvam
from app.services.tools.context import now_utc


async def say(client: AsyncClient, text: str, request_id: str | None = None) -> dict[str, Any]:
    res = await client.post(
        "/api/v1/companion/text",
        json={"request_id": request_id or str(uuid.uuid4()), "text": text},
    )
    assert res.status_code == 200, res.text
    return res.json()


def model_says(monkeypatch: pytest.MonkeyPatch, *replies: str) -> None:
    queue = list(replies)

    async def fake(system: str, user: str, tools: list, **_: Any) -> str:
        return queue.pop(0)

    monkeypatch.setattr(sarvam, "complete", fake)


def calls(*items: tuple[str, dict[str, Any]]) -> str:
    return json.dumps(
        {"type": "tool_calls", "tool_calls": [{"tool": t, "args": a} for t, a in items]}
    )


async def test_one_sentence_plans_and_logs_then_undoes(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    res = await say(client, "drank two glasses of water, lunch was 12 bucks, remind me to call mum")
    assert res["outcome"] == "executed", res
    assert [e["tool"] for e in res["executed"]] == ["water.add", "expense.add", "task.create"]
    assert res["intent"]["label"] in ("plan", "log")
    snapshot = await day(client)
    assert snapshot["water"]["value"] == 2
    assert snapshot["money"]["spent_minor"] == 1200
    assert (await undo(client, batch_id=res["batch_id"])).status_code == 200
    assert (await day(client))["water"]["value"] == 0


async def test_refs_finish_a_task_and_repeat_request_runs_once(client: AsyncClient) -> None:
    await onboard(client)
    await run(client, "task.create", title="Send the invoice")
    request_id = str(uuid.uuid4())
    res = await say(client, "finished the invoice", request_id)
    assert res["outcome"] == "executed", res
    assert await say(client, "finished the invoice", request_id) == res
    assert (await day(client))["tasks"][0]["done"] is True


async def test_question_and_chitchat_change_nothing(client: AsyncClient) -> None:
    await onboard(client)
    assert (await say(client, "what's left today?"))["outcome"] == "answer"
    assert (await say(client, "hello"))["executed"] == []


@pytest.mark.parametrize(
    ("tool", "args", "code"),
    [
        ("db.drop", {}, "unknown_tool"),
        ("day.close", {"date": "2026-01-01"}, "tool_not_allowed"),
        ("water.add", {"glasses": 1, "extra": 1}, "invalid_args"),
        ("task.complete", {"task_ref": "t9"}, "unknown_ref"),
        ("task.complete", {"task_ref": 1}, "unknown_ref"),
    ],
)
async def test_bad_model_calls_are_rejected(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch, tool: str, args: Any, code: str
) -> None:
    await onboard(client)
    model_says(monkeypatch, calls((tool, args)))
    res = await say(client, "drank water and finished a task")
    assert res["executed"] == [] and res["rejected"][0]["code"] == code, res


async def test_a_task_handle_cannot_reach_a_block(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    snapshot = await day(client)
    await run(client, "task.create", title="Task one")
    await run(
        client,
        "block.create",
        title="Block one",
        date=snapshot["date"],
        start="10:00",
        end="11:00",
        kind="focus",
    )
    model_says(monkeypatch, calls(("block.delete", {"block_ref": "t1"})))
    res = await say(client, "delete the block")
    assert res["rejected"][0]["code"] == "unknown_ref", res
    assert len((await day(client))["blocks"]) == 1


async def test_invalid_model_output_runs_nothing(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    model_says(monkeypatch, "Sure, I added it!", '{"type": "tool_calls"}')
    res = await say(client, "drank water")
    assert res["outcome"] == "failed" and res["executed"] == []


async def test_voice_is_transcribed_then_runs_as_text(client: AsyncClient) -> None:
    await onboard(client)
    res = await client.post(
        "/api/v1/companion/transcribe",
        data={"request_id": str(uuid.uuid4())},
        files={"audio": ("a.wav", wav(2), "audio/wav")},
    )
    heard = res.json()
    assert res.status_code == 200 and heard["transcript"] and heard["reply"] is None, heard
    body = await say(client, heard["transcript"])
    assert body["outcome"] == "executed" and len(body["executed"]) == 2, body
    bad = await client.post(
        "/api/v1/companion/transcribe",
        data={"request_id": str(uuid.uuid4())},
        files={"audio": ("a.txt", b"x", "text/plain")},
    )
    assert bad.status_code == 422


async def test_mock_understands_a_time_then_moves_it(client: AsyncClient) -> None:
    await onboard(client)
    assert (await say(client, "gym at 7pm"))["executed"][0]["tool"] == "block.create"
    assert (await say(client, "move gym to 8pm"))["executed"][0]["tool"] == "block.update"
    assert (await day(client))["blocks"][0]["start"] == "20:00"


def test_function_calls_become_a_model_turn() -> None:
    turn = sarvam.turn_json([("water__add", '{"glasses": 2}'), ("clarify", '{"question": "?"}')])
    assert json.loads(turn) == {
        "type": "tool_calls",
        "tool_calls": [{"tool": "water.add", "args": {"glasses": 2}}],
    }
    assert json.loads(sarvam.turn_json([("clarify", '{"question": "Which one?"}')])) == {
        "type": "clarify",
        "question": "Which one?",
    }
    for bad in ([], [("water__add", "{oops")]):
        with pytest.raises(ValueError):
            model_turn.validate_json(sarvam.turn_json(bad))


def test_only_allowed_tools_are_offered() -> None:
    offered = prompt_builder.tool_definitions(frozenset({"water.add"}))
    names = [t["function"]["name"] for t in offered]
    assert names == ["water__add", "clarify", "answer", "unsupported"]


async def test_model_times_are_local_clock(client: AsyncClient, db: Sessions, monkeypatch) -> None:
    await onboard(client)
    day_after = (date.today() + timedelta(days=2)).isoformat()
    args = {"text": "call mum", "date": day_after, "time": "09:00:00.000Z"}
    model_says(monkeypatch, calls(("reminder.create", args)))
    res = await say(client, "remind me to call mum at 9")
    assert res["outcome"] == "executed", res
    assert "09:00" in res["executed"][0]["summary"]


async def test_model_is_asked_for_the_rest_without_repeats(monkeypatch) -> None:
    def call(name: str, args: str) -> Any:
        return SimpleNamespace(id=name + args, function=SimpleNamespace(name=name, arguments=args))

    passes = [
        [call("water__add", '{"glasses": 2}')],
        [call("event__create", '{"title": "Call", "start": "05:00"}')],
        [call("water__add", '{ "glasses": 2 }'), call("event__create", '{"title": "call"}')],
    ]

    async def fake(messages: list, tools: list) -> list:
        return passes.pop(0)

    monkeypatch.setattr(sarvam, "_calls", fake)
    monkeypatch.setattr(sarvam, "is_mock", lambda: False)
    turn = json.loads(await sarvam.complete("system", "user", []))
    assert [c["tool"] for c in turn["tool_calls"]] == ["water.add", "event.create"]


async def test_a_single_request_costs_one_chat_call(monkeypatch) -> None:
    asked = []

    async def fake(messages: list, tools: list) -> list:
        asked.append(tools)
        function = SimpleNamespace(name="water__add", arguments='{"glasses": 2}')
        return [SimpleNamespace(id="1", function=function)]

    monkeypatch.setattr(sarvam, "_calls", fake)
    monkeypatch.setattr(sarvam, "is_mock", lambda: False)
    await sarvam.complete("system", "user", [], passes=1)
    assert len(asked) == 1


@pytest.mark.parametrize(
    ("text", "one"),
    [
        ("Add two glasses of water.", True),
        ("drank water and call mum", False),
        ("Gym moved to 7. Lunch was 12 bucks", False),
        ("read 20 pages, spent 5", False),
        ("I want to finish the deck call the dentist book the flight buy milk today", False),
        ("दो गिलास पानी पिया", False),
    ],
)
def test_which_messages_are_one_request(text: str, one: bool) -> None:
    assert sarvam.is_one_request(text) is one


async def turn(client: AsyncClient, session: str, text: str) -> dict[str, Any]:
    res = await client.post(
        "/api/v1/companion/text",
        json={"request_id": str(uuid.uuid4()), "session_id": session, "text": text},
    )
    assert res.status_code == 200, res.text
    return res.json()


async def rows(db: Sessions, model: type) -> list[Any]:
    async with db() as s:
        return list(await s.scalars(select(model).order_by(model.id)))


async def test_follow_ups_share_a_session_and_can_say_it(client: AsyncClient, db: Sessions) -> None:
    await onboard(client)
    session = str(uuid.uuid4())
    await turn(client, session, "gym at 7pm")
    res = await turn(client, session, "make it 8")
    assert res["executed"][0]["tool"] == "block.update", res
    assert (await day(client))["blocks"][0]["start"] == "20:00"
    turns = await rows(db, CompanionTurn)
    assert len(await rows(db, CompanionSession)) == 1
    assert turns[0].session_id == turns[1].session_id is not None


async def test_undo_that_reverts_the_last_change_of_the_session(client: AsyncClient) -> None:
    await onboard(client)
    session = str(uuid.uuid4())
    await turn(client, session, "drank two glasses of water")
    await turn(client, session, "drank one glass of water")
    res = await turn(client, session, "Undo that.")
    assert res["reply_text"].startswith("Undid"), res
    assert (await day(client))["water"]["value"] == 2
    await turn(client, session, "Can you undo the last task?")
    assert (await day(client))["water"]["value"] == 0
    assert "nothing to undo" in (await turn(client, session, "undo"))["reply_text"]


async def test_a_reminder_is_moved_not_duplicated(client: AsyncClient) -> None:
    await onboard(client)
    tomorrow = str(date.today() + timedelta(days=2))
    made = await run(client, "reminder.create", text="Call", date=tomorrow, time="17:00")
    assert made["executed"], made
    moved = await run(client, "reminder.update", reminder_ref=1, time="17:15")
    assert f"{tomorrow} 17:15" in moved["reply_text"], moved


async def test_closed_idle_and_other_sessions_start_fresh(
    client: AsyncClient, db: Sessions
) -> None:
    await onboard(client)
    session = str(uuid.uuid4())
    await turn(client, session, "drank one glass of water")
    assert (await client.post(f"/api/v1/companion/sessions/{session}/end")).status_code == 204
    assert "nothing to undo" in (await turn(client, session, "undo"))["reply_text"]
    async with db() as s:
        await s.execute(
            update(CompanionSession)
            .where(CompanionSession.ended_at.is_(None))
            .values(last_turn_at=now_utc() - timedelta(minutes=11))
        )
        await s.commit()
    await turn(client, session, "drank one glass of water")
    assert [r.end_reason for r in await rows(db, CompanionSession)] == ["closed", "idle", None]


async def test_history_is_compact_and_marks_undone(client: AsyncClient, monkeypatch) -> None:
    await onboard(client)
    session = str(uuid.uuid4())
    await turn(client, session, "gym at 7pm")
    await turn(client, session, "undo")
    await turn(client, session, "remind me to call mum")
    seen: list[dict[str, Any]] = []

    async def fake(system: str, user: str, tools: list, **_: Any) -> str:
        seen.append(json.loads(user))
        return '{"type": "unsupported"}'

    monkeypatch.setattr(sarvam, "complete", fake)
    await turn(client, session, "and what about that")
    history = seen[0]["history"]
    assert history[0]["done"][0]["status"] == "undone"
    assert history[-1]["done"][0]["ref"] == "t1"
    assert len(json.dumps(history)) <= 1600


async def test_more_than_twenty_calls_runs_twenty_and_says_so(
    client: AsyncClient, monkeypatch
) -> None:
    await onboard(client)
    notes = [("note.add", {"text": f"note {i}"}) for i in range(22)]
    model_says(monkeypatch, calls(*notes))
    res = await say(client, "note a lot of things")
    assert len(res["executed"]) == 20 and len(res["rejected"]) == 2, res
    assert res["rejected"][0]["code"] == "too_many_calls"


async def test_brain_dump_in_mock(client: AsyncClient) -> None:
    await onboard(client)
    res = await say(
        client,
        "Today I need to finish the pitch deck, that's my top priority, then call the dentist, "
        "block 2 to 4 pm for coding, gym at 7, and tomorrow I need to buy a gift for Ana",
    )
    tools = sorted(e["tool"] for e in res["executed"])
    assert tools == ["block.create"] * 2 + ["task.create"] * 3, res
    tasks = (await day(client))["tasks"]
    assert [t["top_three"] for t in tasks if "pitch" in t["title"]] == [True]


async def test_long_voice_in_segments_and_daily_quota(
    client: AsyncClient, db: Sessions, monkeypatch
) -> None:
    monkeypatch.setattr(get_settings(), "voice_seconds_per_day", 60)
    await onboard(client)

    async def voice(seconds: int) -> dict[str, Any]:
        res = await client.post(
            "/api/v1/companion/transcribe",
            data={"request_id": str(uuid.uuid4())},
            files=[("audio", ("a", wav(seconds), "audio/wav"))] * 2,
        )
        assert res.status_code == 200, res.text
        return res.json()

    first = await voice(29)
    assert first["transcript"].count("glasses") == 2, first
    assert (await say(client, first["transcript"]))["executed"]
    assert (await voice(2))["reply"]["outcome"] == "quota_exceeded"
    usage = await rows(db, SarvamUsage)
    assert {u.product for u in usage} == {"stt", "triage", "chat"}
    res = await client.request("DELETE", "/api/v1/privacy/account", json={"password": PASSWORD})
    assert res.status_code == 204, res.text
    assert None not in {u.user_id for u in await rows(db, SarvamUsage)}  # soft delete keeps it


async def test_a_correction_swaps_an_expense_and_takes_back_water(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    await say(client, "drank two glasses of water, lunch was 40 bucks")
    today = date.fromisoformat((await day(client))["date"])
    lunch = {"amount_minor": 3500, "label": "lunch", "category": "food", "date": str(today)}
    model_says(
        monkeypatch,
        calls(
            ("expense.delete", {"expense_ref": "x1"}),
            ("expense.add", lunch),
            ("water.remove", {"glasses": 1}),
        ),
        calls(("water.remove", {"glasses": 5})),
    )
    res = await say(client, "drank less water, lunch was 35 bucks")
    assert [e["tool"] for e in res["executed"]] == ["expense.delete", "expense.add", "water.remove"]
    assert (await day(client))["water"]["value"] == 1
    refused = await say(client, "drank less water")
    assert refused["rejected"][0]["code"] == "rule_violation:nothing_to_remove", refused
    await undo(client, batch_id=res["batch_id"])
    assert (await day(client))["water"]["value"] == 2


async def test_a_correction_does_not_log_an_earlier_entry_again(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    session = str(uuid.uuid4())
    water = ("water.add", {"glasses": 2})
    model_says(
        monkeypatch, calls(water), calls(water), calls(("water.remove", {"glasses": 1}), water)
    )
    await turn(client, session, "drank two glasses of water")
    await turn(client, session, "drank two glasses of water again")
    assert (await day(client))["water"]["value"] == 4  # a plain repeat still counts
    res = await turn(client, session, "drank one less glass of water")
    assert [e["tool"] for e in res["executed"]] == ["water.remove"], res
    assert res["rejected"][0]["code"] == "duplicate"
    assert (await day(client))["water"]["value"] == 3


async def test_an_expense_is_edited_in_place_and_undone(
    client: AsyncClient, db: Sessions, monkeypatch: pytest.MonkeyPatch
) -> None:
    await onboard(client)
    session = str(uuid.uuid4())
    await turn(client, session, "lunch was 90 bucks")
    change = ("expense.update", {"expense_ref": "x1", "amount_minor": 6000})
    model_says(monkeypatch, calls(change), calls(change))
    res = await turn(client, session, "make it 60")
    assert res["reply_text"].lower() == "changed lunch to 60.00 inr.", res
    assert [r.amount_minor for r in await rows(db, Expense)] == [6000]
    again = await turn(client, session, "make it 60")
    assert again["rejected"][0]["code"] == "rule_violation:no_change", again
    await undo(client, batch_id=res["batch_id"])
    assert [r.amount_minor for r in await rows(db, Expense)] == [9000]


def test_tools_are_offered_by_topic() -> None:
    allowed = orchestrator._allowed
    money = allowed({"topic_money": 0.9, "topic_health": 0.1}, "log", {"log"}, set())
    assert {"expense.add", "expense.update", "bill.create"} <= money
    assert "water.add" not in money
    both = allowed({"topic_health": 0.9}, "log", {"log"}, {"money"})  # what just changed
    assert {"expense.update", "water.remove"} <= both
    assert "block.create" not in both
    assert "water.add" in allowed({}, "log", {"log"}, set())  # no topic: by intent
    assert {"task.complete", "block.create"} <= allowed({}, "log", {"log"}, {"schedule"})
    assert not allowed({"topic_health": 0.9}, "question", {"question"}, {"health"})


async def test_a_meeting_lasts_half_an_hour_and_keeps_its_length_when_moved(
    client: AsyncClient,
) -> None:
    await onboard(client)
    tomorrow = str(date.fromisoformat((await day(client))["date"]) + timedelta(days=1))
    made = await run(
        client, "event.create", title="Ravi", date=tomorrow, kind="other", start="17:00"
    )
    assert made["executed"][0]["summary"] == f"Added Ravi on {tomorrow}, 17:00–17:30", made
    event = (await day(client))["events"][0]
    moved = await run(client, "event.update", event_ref=event["id"], start="18:15")
    assert moved["executed"][0]["summary"].endswith("18:15–18:45)"), moved


def _call(name: str, **args: Any) -> SimpleNamespace:
    function = SimpleNamespace(name=name, arguments=json.dumps(args))
    return SimpleNamespace(id=name, function=function)


@pytest.mark.parametrize(
    ("second", "follow_up"),
    [
        ([_call("task__create", title="call the bank")], None),  # done without the answer
        ([], "What time?"),  # still open: ask the person
        (sarvam.SarvamError("down"), "What time?"),
    ],
)
async def test_a_question_beside_actions_is_never_dropped(
    monkeypatch: pytest.MonkeyPatch, second: Any, follow_up: str | None
) -> None:
    monkeypatch.setattr(get_settings(), "sarvam_mock", False)
    first = [_call("water__add", glasses=1), _call("clarify", question="What time?")]
    replies = [first, second, []]

    async def fake(messages: list, tools: list) -> list:
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(sarvam, "_calls", fake)
    turn = json.loads(await sarvam.complete("s", "u", [], passes=3))
    assert turn.get("follow_up") == follow_up, turn


@pytest.mark.parametrize(
    "content",
    [
        'functions.water__add({"glasses": 1})\nfunctions.drop__db({})',
        '<function=water__add>\n{"glasses": 1}\n</function>',
        '```json\n[{"type": "function", "function": "water__add", "arguments": {"glasses": 1}}]```',
        '[{"name": "water__add", "arguments": {"glasses": 1}}]',
        '[{"function": {"name": "water__add", "arguments": "{\\"glasses\\": 1}"}}]',
    ],
)
def test_calls_written_as_text_are_read_for_offered_tools_only(content: str) -> None:
    (call,) = sarvam.written_calls(content, {"water__add"})
    assert call.function.name == "water__add"
    assert json.loads(call.function.arguments) == {"glasses": 1}
    assert sarvam.written_calls("All done. I logged [1] glass {of water}.", {"water__add"}) == []

import json
import uuid
from typing import Any

import pytest
from conftest import Sessions
from httpx import AsyncClient
from test_tools import day, onboard, run, undo

from app.configs.settings import get_settings
from app.services.sarvam import client as sarvam


@pytest.fixture(autouse=True)
def mock_sarvam(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(get_settings(), "sarvam_mock", True)


async def say(client: AsyncClient, text: str, request_id: str | None = None) -> dict[str, Any]:
    res = await client.post(
        "/api/v1/companion/text",
        json={"request_id": request_id or str(uuid.uuid4()), "text": text},
    )
    assert res.status_code == 200, res.text
    return res.json()


def model_says(monkeypatch: pytest.MonkeyPatch, *replies: str) -> None:
    queue = list(replies)

    async def fake(system: str, user: str) -> str:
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


async def test_voice_runs_the_same_turn(client: AsyncClient) -> None:
    await onboard(client)
    res = await client.post(
        "/api/v1/companion/voice",
        data={"request_id": str(uuid.uuid4())},
        files={"audio": ("a.webm", b"fake", "audio/webm")},
    )
    body = res.json()
    assert res.status_code == 200 and body["outcome"] == "executed", body
    assert body["transcript"] and len(body["executed"]) == 2
    bad = await client.post(
        "/api/v1/companion/voice",
        data={"request_id": str(uuid.uuid4())},
        files={"audio": ("a.txt", b"x", "text/plain")},
    )
    assert bad.status_code == 422


async def test_mock_understands_a_time_then_moves_it(client: AsyncClient) -> None:
    await onboard(client)
    assert (await say(client, "gym at 7pm"))["executed"][0]["tool"] == "block.create"
    assert (await say(client, "move gym to 8pm"))["executed"][0]["tool"] == "block.update"
    assert (await day(client))["blocks"][0]["start"] == "20:00"

"""The only module that talks to Sarvam (AGENTS.md §10). Never logs keys, audio or text."""

import json
import logging
import re
from dataclasses import dataclass
from functools import lru_cache
from time import perf_counter
from typing import Any

from sarvamai import AsyncSarvamAI

from app.configs.settings import get_settings
from app.services.sarvam import usage
from app.services.sarvam.mock import model as mock

log = logging.getLogger("zeno.sarvam")

CHAT_MODEL = "sarvam-105b"
STT_MODEL = "saaras:v4"
TRIAGE_MODEL = "sarvam-prism"
# Function names can't contain a dot, so `water.add` is sent as `water__add`.
NAME_DOT = "__"
# Functions for replying without acting. They never reach the executor.
REPLIES = ("clarify", "answer", "unsupported")
# The model often makes one call for a sentence that asks for two things, so it is asked again.
MAX_PASSES = 3
LONG_PASSES = 6  # a brain dump
LONG_WORDS = 40
_ANYTHING_ELSE = (
    "Done. Compare with `utterance` only, never `history`: if another request in it has no "
    "call yet, call that function now. If all are covered, reply without a call."
)
# What can join two requests in one message.
_JOINERS = re.compile(r"[,;&]|[.!?]\s+\S|\b(and|also|then|plus|aur)\b", re.IGNORECASE)
ONE_REQUEST_WORDS = 12
_OPTIONS = {"max_retries": 2, "timeout_in_seconds": 30}

INTENT_QUESTIONS = {
    "plan": "Does the message ask to schedule, move, change or remove something still to be done "
    "or kept on a list (a task, time block, event, bill, reminder, habit, grocery, chore, goal "
    "or plan for the day)? Recording water, steps, money spent or other measurements is not "
    "planning.",
    "log": "Does the message give something to record that was done or measured (water, steps, "
    "pages, money spent or saved, sleep, exercise, a habit or task finished, a call made, a "
    "plant watered, mood)? This includes requests like 'add 2 glasses of water', and "
    "corrections such as 'lunch was 350, not 400' or 'take back one glass'.",
    "note": "Does the message ask to write down a note or something the speaker is grateful for?",
    "question": "Does the message ask a question about the speaker's own day?",
    "chitchat": "Is the message only a greeting or small talk?",
    "unsupported": "Does the message ask for something a personal day planner cannot do?",
}


# Asked in the same Prism call as the intents. Keys match the tool topics in the registry.
TOPIC_PREFIX = "topic_"
_ABOUT = {
    "money": "money: spending, an expense or its amount, a bill, savings or a trip budget",
    "health": "health or the body: water, steps, sleep, food eaten, exercise, yoga or mood",
    "schedule": "something at a date or time: a meeting, appointment, event, time block, reminder, "
    "the day's plan or a trip stop",
    "tasks": "a to-do, task, habit, goal, milestone or focus session",
    "notes": "a note, journal entry, gratitude or review",
    "study": "books, reading, study subjects or flash cards",
    "home": "groceries or another list, a meal plan, a chore, a plant or keeping up with a person",
}
TOPIC_QUESTIONS = {
    TOPIC_PREFIX + key: f"Is any part of the message about {about}?"
    for key, about in _ABOUT.items()
}


class SarvamError(Exception):
    """A Sarvam call failed. The turn is abandoned; nothing is written."""


@dataclass(frozen=True)
class Transcript:
    text: str
    language_code: str | None = None


def is_mock() -> bool:
    return get_settings().sarvam_mock


@lru_cache
def _client() -> AsyncSarvamAI:
    key = get_settings().sarvam_api_key
    if not key:
        raise SarvamError("SARVAM_API_KEY is not set")
    return AsyncSarvamAI(api_subscription_key=key)


async def transcribe(audio: bytes, mime: str, *, seconds: int = 0) -> Transcript:
    if is_mock():
        usage.record("stt", STT_MODEL, "transcribe", seconds, "seconds", status="mock")
        return Transcript(mock.TRANSCRIPT, "en-IN")
    since = perf_counter()
    try:
        result = await _client().speech_to_text.transcribe(
            file=("speech", audio, mime),
            model=STT_MODEL,
            mode="transcribe",
            language_code="unknown",
            request_options=_OPTIONS,
        )
    except SarvamError:
        raise
    except Exception as error:
        log.warning("stt failed: %s", type(error).__name__)
        usage.record("stt", STT_MODEL, "transcribe", 0, "seconds", since=since, status="error")
        raise SarvamError("speech to text failed") from error
    usage.record("stt", STT_MODEL, "transcribe", seconds, "seconds", since=since)
    return Transcript(result.transcript, result.language_code)


async def triage(text: str) -> dict[str, float]:
    """Probability for each intent and topic. Independent questions, so one sentence can be
    several of each."""
    if is_mock():
        usage.record("triage", TRIAGE_MODEL, "intent", len(text), "chars", status="mock")
        return mock.triage(text)
    since = perf_counter()
    try:
        result = await _client().decisions.create(
            model=TRIAGE_MODEL,
            state=text,
            questions={
                k: {"type": "noul", "instructions": q}
                for k, q in (INTENT_QUESTIONS | TOPIC_QUESTIONS).items()
            },
            request_options=_OPTIONS,
        )
        usage.record("triage", TRIAGE_MODEL, "intent", len(text), "chars", since=since)
        return {k: float(result.answers[k].noul) for k in INTENT_QUESTIONS | TOPIC_QUESTIONS}
    except SarvamError:
        raise
    except Exception as error:
        log.warning("triage failed: %s", type(error).__name__)
        usage.record("triage", TRIAGE_MODEL, "intent", 0, "chars", since=since, status="error")
        raise SarvamError("intent triage failed") from error


def turn_json(calls: list[tuple[str, str]]) -> str:
    """The model's function calls as one `ModelTurn` object. Actions win over replies.

    Anything unreadable comes back as text that fails validation, so it is never run.
    """
    try:
        parsed = [(name, json.loads(arguments or "{}")) for name, arguments in calls]
    except json.JSONDecodeError:
        return "arguments were not valid JSON"
    actions = [
        {"tool": name.replace(NAME_DOT, "."), "args": args}
        for name, args in parsed
        if name not in REPLIES
    ]
    if actions:
        return json.dumps({"type": "tool_calls", "tool_calls": actions})
    if not parsed or not isinstance(parsed[0][1], dict):
        return "no function was called"
    name, args = parsed[0]
    return json.dumps({**args, "type": name})


async def _calls(messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> list[Any]:
    since = perf_counter()
    try:
        result = await _client().chat.completions_v2(
            model=CHAT_MODEL,
            messages=messages,
            reasoning_effort="low",
            temperature=0,
            max_tokens=8192,  # reasoning is counted in this
            tools=tools,
            # Never "required": on sarvam-105b that turns reasoning off and it guesses.
            tool_choice="auto",
            parallel_tool_calls=True,
            request_options=_OPTIONS,
        )
    except SarvamError:
        raise
    except Exception as error:
        log.warning("chat failed: %s", type(error).__name__)
        usage.record("chat", CHAT_MODEL, "turn", 0, "tokens", since=since, status="error")
        raise SarvamError("chat failed") from error
    spent = result.usage
    tokens = (spent.prompt_tokens or 0) + (spent.completion_tokens or 0) if spent else 0
    usage.record("chat", CHAT_MODEL, "turn", tokens, "tokens", since=since)
    return result.choices[0].message.tool_calls or []


def _key(name: str, arguments: str) -> tuple[str, str]:
    """What makes two calls the same: the tool and what it is about, else all its arguments.

    So a second pass can't save "call" again as another event with a slightly different time.
    """
    try:
        args = json.loads(arguments or "{}")
        about = next((args[k] for k in ("title", "text", "label", "name") if args.get(k)), None)
        return name, str(about).casefold() if about else json.dumps(args, sort_keys=True)
    except (json.JSONDecodeError, AttributeError):
        return name, arguments


def is_one_request(text: str) -> bool:
    """Plainly a single short request. Anything doubtful, or not in Latin script, is not."""
    short = len(text.split()) <= ONE_REQUEST_WORDS
    return short and text.isascii() and not _JOINERS.search(text.strip())


def passes_for(text: str) -> int:
    """How many chat requests a message may need."""
    if is_one_request(text):
        return 1
    return LONG_PASSES if len(text.split()) > LONG_WORDS else MAX_PASSES


async def complete(
    system: str, user: str, tools: list[dict[str, Any]], *, passes: int = MAX_PASSES
) -> str:
    """One turn from the chat model as `ModelTurn` JSON. `user` is the JSON turn context.

    With one pass, a simple command costs one chat request.
    """
    if is_mock():
        usage.record("chat", CHAT_MODEL, "turn", 0, "tokens", status="mock")
        return mock.complete(user)
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    calls = await _calls(messages, tools)
    found = [(c.function.name, c.function.arguments) for c in calls]
    seen = {_key(*call) for call in found}
    for _ in range(passes - 1):
        if all(c.function.name in REPLIES for c in calls):  # nothing was done, so nothing is left
            break
        messages.append(
            {
                "role": "assistant",
                "content": "",
                "tool_calls": [
                    {
                        "id": c.id,
                        "type": "function",
                        "function": {"name": c.function.name, "arguments": c.function.arguments},
                    }
                    for c in calls
                ],
            }
        )
        messages += [
            {"role": "tool", "tool_call_id": c.id, "content": _ANYTHING_ELSE} for c in calls
        ]
        try:
            more = await _calls(messages, tools)
        except SarvamError:
            break  # keep what was understood; the reply lists exactly what was done
        calls = [
            c
            for c in more
            if c.function.name not in REPLIES
            and _key(c.function.name, c.function.arguments) not in seen
        ]
        seen |= {_key(c.function.name, c.function.arguments) for c in calls}
        found += [(c.function.name, c.function.arguments) for c in calls]
    return turn_json(found)

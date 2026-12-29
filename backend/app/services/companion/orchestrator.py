"""One companion turn: session, triage, context, model, executor."""

import re
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.configs.settings import get_settings
from app.custom_types.companion import (
    AnswerTurn,
    ClarifyTurn,
    ModelTurn,
    ToolCallsTurn,
    model_turn,
)
from app.custom_types.tools import CompanionResponse, Outcome, TurnMeta
from app.orm.models import CompanionTurn, ToolExecution, User
from app.services.companion import context, history, prompt_builder, sessions
from app.services.sarvam import client as sarvam
from app.services.tools import executor
from app.services.tools.registry import TOOLS

ALSO_ALLOW = 0.5  # a second intent or topic in the same sentence unlocks its tools too
CAPTURE = frozenset({"task.create", "note.add", "reminder.create"})  # catch-alls
MAX_TEXT = 12_000  # about ten minutes of speech
# A direct command from the user, so no model is asked.
UNDO = re.compile(
    r"^((hey|hi|hello|ok|okay|yo) zeno[ ,]+)?((can|could|would) you[ ,]+)?(please[ ,]+)?"
    r"(undo|revert|scratch)"
    r"( that| it| this| (the|my) (last|previous)( one| thing| change| task| action| entry)?)?"
    r"( please)?[ .!?]*$",
    re.IGNORECASE,
)

# Said outright, so no model is asked. Other wordings and languages reach the model's tool.
CLOSE_DAY = re.compile(
    r"^((hey|hi|hello|ok|okay|yo) \w+[ ,]+)?((can|could|would) (you|we)[ ,]+|let'?s )?"
    r"(please[ ,]+)?((close|wrap up|end) (the|my|this) day|"
    r"(mera )?din (band|khatam) kar(o| do| dijiye)?|(मेरा )?दिन (बंद|खत्म|ख़त्म) कर(ो| दो| दीजिए)?)"
    r"( please| now| with me)?[ .!?।]*$",
    re.IGNORECASE,
)
CLOSING = "Let's close your day."

# A report about Zeno said outright: sent as worded, with no model asked.
REPORT = re.compile(
    r"^(?:(?:hey|hi|hello|ok|okay|yo) zeno[ ,.!]+)?(?:(?:can|could) you[ ,]+)?(?:please[ ,]+)?"
    r"(?:report (?:a |this |an )?(?P<bug>bug|problem|issue)|"
    r"(?:send|give) (?:some )?(?P<idea>feedback)|(?:i have )?(?:a )?(?P<wish>feature request))"
    r"(?![a-z])[\s:;,.\-–—]*(?P<message>.*)$",
    re.IGNORECASE | re.DOTALL,
)
WHAT_HAPPENED = "Sure. Say “report a bug”, then what happened, in one go."

UNSUPPORTED = (
    "That's outside what I can do. I handle your plan, goals, trips, habits, health, reading and "
    "money."
)
CHITCHAT = "Hi. What's next?"
UNSURE = "I didn't quite get that. What should I do?"
NOT_UNDERSTOOD = "Sorry, I missed that. Can you say it another way?"
UNAVAILABLE = "I couldn't reach the AI service. Nothing was changed."
BUSY = (
    "Zeno is very busy right now, so nothing was changed. Try again later. "
    "You can still add things by hand."
)
TOO_LONG = "That was too long to take in one go. Nothing was changed. Try it in two parts."
NOTHING_TO_UNDO = "There's nothing to undo in this conversation. Older changes are under Activity."


def _plain(text: str) -> str:
    """Model text is shown as text: drop markup characters."""
    return " ".join(text.translate(str.maketrans("", "", "<>*_`#")).split())


async def ask_model(
    system: str, user_message: str, tools: list[dict[str, Any]], *, passes: int
) -> ModelTurn | None:
    """One retry with the validation error appended, then give up (no tool runs)."""
    message = user_message
    for _ in range(2):
        raw = await sarvam.complete(system, message, tools, passes=passes)
        try:
            return model_turn.validate_json(raw)
        except ValidationError as error:
            first = error.errors()[0]["msg"]
            message = f"{user_message}\n\nYour last reply was invalid: {first}. Call a function."
    return None


async def _undo(
    db: AsyncSession, user: User, session_id: int, request_id: str, meta: TurnMeta
) -> CompanionResponse | None:
    """Revert the latest change made in this session, if there is one."""
    batch_id = await db.scalar(
        select(ToolExecution.batch_id)
        .join(CompanionTurn, CompanionTurn.id == ToolExecution.turn_id)
        .where(
            CompanionTurn.session_id == session_id,
            ToolExecution.user_id == user.id,
            ToolExecution.status == "executed",
        )
        .order_by(ToolExecution.id.desc())
        .limit(1)
    )
    if batch_id is None:
        return None
    return await executor.undo_executions(
        db, user, request_id=request_id, batch_id=batch_id, meta=meta
    )


async def _logged(db: AsyncSession, user_id: int, session_id: int) -> frozenset[str]:
    """Counted entries this session has added and not undone."""
    rows = await db.execute(
        select(ToolExecution.tool, ToolExecution.args_json)
        .join(CompanionTurn, CompanionTurn.id == ToolExecution.turn_id)
        .where(
            CompanionTurn.session_id == session_id,
            ToolExecution.user_id == user_id,
            ToolExecution.status == "executed",
            ToolExecution.tool.in_(executor.COUNTED),
        )
    )
    return frozenset(executor.entry_key(tool, args) for tool, args in rows)


async def _session_topics(db: AsyncSession, past: list[CompanionTurn]) -> set[str]:
    """Everything changed in this session, so "mark that one done" still has the right tools."""
    rows = await db.execute(
        select(ToolExecution.turn_id, ToolExecution.tool).where(
            ToolExecution.turn_id.in_([t.id for t in past]),
            ToolExecution.status.in_(("executed", "undone")),
        )
    )
    return {TOOLS[tool].topic for _, tool in rows if tool in TOOLS}


def _allowed(
    scores: dict[str, float], label: str, labels: set[str], recent: set[str]
) -> frozenset[str]:
    """The tools to offer: those of the topics in play, else those of the intents."""
    if label == "question" and not labels & {"plan", "log", "note"}:
        return frozenset()  # asking changes nothing
    heard = {
        key.removeprefix(sarvam.TOPIC_PREFIX)
        for key, score in scores.items()
        if key.startswith(sarvam.TOPIC_PREFIX) and score >= ALSO_ALLOW
    }
    return frozenset(
        name
        for name, spec in TOOLS.items()
        if "llm" in spec.sources
        # With no topic heard, the intents decide; what just changed is added either way.
        and (spec.topic in heard | recent or (not heard and bool(spec.intents & labels)))
    )


async def run_text(
    db: AsyncSession, user: User, *, request_id: str, text: str, session_id: str | None = None
) -> CompanionResponse:
    if (stored := await executor.stored_response(db, user.id, request_id)) is not None:
        return stored
    meta = TurnMeta(transcript=text[:MAX_TEXT], prompt_version=prompt_builder.PROMPT_VERSION)

    async def reply(outcome: Outcome, message: str) -> CompanionResponse:
        return await executor.record_reply(
            db, user, request_id=request_id, outcome=outcome, reply_text=message, meta=meta
        )

    def unavailable(error: sarvam.SarvamError) -> CompanionResponse:
        # Not stored, so the same request can be retried.
        message = BUSY if error.busy else UNAVAILABLE
        return CompanionResponse(
            request_id=request_id, outcome="failed", transcript=text, reply_text=message
        )

    if len(text) > MAX_TEXT:
        return CompanionResponse(
            request_id=request_id, outcome="failed", transcript=text, reply_text=TOO_LONG
        )
    session = await sessions.current(db, user, session_id)
    meta.session_id = session.id

    if UNDO.match(text.strip()):
        try:
            undone = await _undo(db, user, session.id, request_id, meta)
        except executor.UndoRejectedError as error:
            return await reply("failed", error.message)
        return undone or await reply("answer", NOTHING_TO_UNDO)

    async def close_day() -> CompanionResponse:
        return await executor.record_reply(
            db,
            user,
            request_id=request_id,
            outcome="answer",
            reply_text=CLOSING,
            meta=meta,
            flow="close_day:start",
        )

    if CLOSE_DAY.match(text.strip()):
        return await close_day()

    if said := REPORT.match(text.strip()):
        if not (message := said["message"].strip()):
            return await reply("clarify", WHAT_HAPPENED)
        kind = "bug" if said["bug"] else "idea"
        return await executor.execute(
            db,
            user,
            request_id=request_id,
            calls=[("report.send", {"message": message[:500], "kind": kind})],
            source="llm",
            meta=meta,
        )

    past = await history.turns(db, session.id)
    last = past[-1] if past else None
    asked = last is not None and (
        last.outcome == "clarify" or bool(last.response_json.get("follow_up"))
    )
    try:
        # An answer to our question is read together with what it answers.
        heard = f"{past[-1].transcript}\n{text}" if asked else text
        await db.commit()  # hand the connection back: a model call can take seconds
        scores = await sarvam.triage(heard)
    except sarvam.SarvamError as error:
        return unavailable(error)
    label = max(sarvam.INTENT_QUESTIONS, key=lambda k: scores[k])
    meta.intent, meta.confidence = label, round(scores[label], 3)

    # A follow-up ("the run", "at 8 instead") has no clear intent of its own.
    if not asked:
        if label == "chitchat" and scores[label] >= get_settings().intent_min_confidence:
            return await reply("answer", CHITCHAT)
        if not past:
            on_topic = any(
                v >= ALSO_ALLOW for k, v in scores.items() if k.startswith(sarvam.TOPIC_PREFIX)
            )
            if scores[label] < get_settings().intent_min_confidence and not on_topic:
                return await reply("clarify", UNSURE)
            # Something the planner keeps was clearly heard ("what are my goals?"): let the model
            # look at the snapshot, which can still answer unsupported, rather than refuse here.
            if label == "unsupported" and not on_topic:
                return await reply("unsupported", UNSUPPORTED)

    labels = {k for k in sarvam.INTENT_QUESTIONS if scores[k] >= ALSO_ALLOW} | {label}
    labels |= {t.intent for t in past[-2:] if t.intent}
    allowed = _allowed(scores, label, labels, await _session_topics(db, past))
    # A passing remark in a longer message ("and the tap leaks") is too faint to pick its topic.
    if allowed and not sarvam.is_one_request(text):
        allowed |= CAPTURE
    if allowed:
        allowed |= {"close_day.start", "report.send"}

    snapshot, refs = await context.build(db, user)
    meta.ref_map = refs.as_json()
    earlier = await history.build(db, past, refs)
    await db.commit()  # as above
    try:
        turn = await ask_model(
            prompt_builder.system_prompt(),
            prompt_builder.user_prompt(snapshot, text, earlier),
            prompt_builder.tool_definitions(allowed),
            # An answer to our question may finish a request that held several.
            passes=max(
                sarvam.passes_for(t or "") for t in (text, past[-1].transcript if asked else "")
            ),
        )
    except sarvam.SarvamError as error:
        return unavailable(error)

    if turn is None:
        return await reply("failed", NOT_UNDERSTOOD)
    meta.model_output = turn.model_dump(mode="json")
    if isinstance(turn, ToolCallsTurn):
        if [c.tool for c in turn.tool_calls] == ["close_day.start"]:
            return await close_day()
        return await executor.execute(
            db,
            user,
            request_id=request_id,
            calls=[(c.tool, c.args) for c in turn.tool_calls],
            source="llm",
            allowed=allowed,
            refs=refs.ids,
            meta=meta,
            logged=await _logged(db, user.id, session.id),
            follow_up=_plain(turn.follow_up) if turn.follow_up else None,
        )
    if isinstance(turn, ClarifyTurn):
        return await reply("clarify", _plain(turn.question))
    if isinstance(turn, AnswerTurn):
        return await reply("answer", _plain(turn.answer))
    return await reply("unsupported", UNSUPPORTED)

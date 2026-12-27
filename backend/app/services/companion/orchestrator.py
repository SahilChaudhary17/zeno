"""One companion turn (AGENTS.md §8.3.3): triage, context, model, executor."""

from datetime import timedelta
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
from app.orm.models import CompanionTurn, User
from app.services.companion import context, prompt_builder
from app.services.sarvam import client as sarvam
from app.services.tools import executor
from app.services.tools.context import now_utc
from app.services.tools.registry import TOOLS

ALSO_ALLOW = 0.5  # a second intent in the same sentence unlocks its tools too
FOLLOW_UP = timedelta(minutes=2)

UNSUPPORTED = (
    "I can help with your plan, habits, health, reading, money and notes. I can't do that yet."
)
CHITCHAT = "Hi! Tell me what to plan, log or note."
UNSURE = "Do you want to plan, log or note something?"
NOT_UNDERSTOOD = "Sorry, I didn't catch that. Could you say it another way?"
UNAVAILABLE = "I couldn't reach the AI service. Nothing was changed."


def _plain(text: str) -> str:
    """Model text is shown as text: drop markup characters."""
    return " ".join(text.translate(str.maketrans("", "", "<>*_`#")).split())


async def _previous(db: AsyncSession, user: User) -> CompanionTurn | None:
    """The last turn, if it asked a question moments ago."""
    turn = await db.scalar(
        select(CompanionTurn)
        .where(CompanionTurn.user_id == user.id, CompanionTurn.source == "llm")
        .order_by(CompanionTurn.id.desc())
        .limit(1)
    )
    if turn and turn.outcome == "clarify" and now_utc() - turn.created_at < FOLLOW_UP:
        return turn
    return None


async def _ask_model(
    system: str, user_message: str, tools: list[dict[str, Any]], *, one_request: bool
) -> ModelTurn | None:
    """One retry with the validation error appended, then give up (no tool runs)."""
    message = user_message
    for _ in range(2):
        raw = await sarvam.complete(system, message, tools, one_request=one_request)
        try:
            return model_turn.validate_json(raw)
        except ValidationError as error:
            first = error.errors()[0]["msg"]
            message = f"{user_message}\n\nYour last reply was invalid: {first}. Call a function."
    return None


async def run_text(
    db: AsyncSession, user: User, *, request_id: str, text: str
) -> CompanionResponse:
    if (stored := await executor.stored_response(db, user.id, request_id)) is not None:
        return stored
    meta = TurnMeta(transcript=text[:2000], prompt_version=prompt_builder.PROMPT_VERSION)

    async def reply(outcome: Outcome, message: str) -> CompanionResponse:
        return await executor.record_reply(
            db, user, request_id=request_id, outcome=outcome, reply_text=message, meta=meta
        )

    def unavailable() -> CompanionResponse:  # not stored, so the same request can be retried
        return CompanionResponse(
            request_id=request_id, outcome="failed", transcript=text, reply_text=UNAVAILABLE
        )

    previous = await _previous(db, user)
    try:
        scores = await sarvam.triage(text)
    except sarvam.SarvamError:
        return unavailable()
    label = max(scores, key=lambda k: scores[k])
    meta.intent, meta.confidence = label, round(scores[label], 3)

    # An answer to our own question ("the run", "12") has no intent of its own.
    if previous is None:
        if scores[label] < get_settings().intent_min_confidence:
            return await reply("clarify", UNSURE)
        if label == "unsupported":
            return await reply("unsupported", UNSUPPORTED)
        if label == "chitchat":
            return await reply("answer", CHITCHAT)

    labels = {k for k, v in scores.items() if v >= ALSO_ALLOW} | {label}
    if previous is not None and previous.intent:
        labels.add(previous.intent)
    allowed = frozenset(
        name for name, spec in TOOLS.items() if "llm" in spec.sources and spec.intents & labels
    )

    snapshot, refs = await context.build(db, user)
    meta.ref_map = refs.as_json()
    follow_up = None
    if previous is not None:
        follow_up = {
            "user_said": previous.transcript or "",
            "you_asked": previous.response_json.get("reply_text", ""),
        }
    try:
        turn = await _ask_model(
            prompt_builder.system_prompt(),
            prompt_builder.user_prompt(snapshot, text, follow_up),
            prompt_builder.tool_definitions(allowed),
            # An answer to our question may finish a request that held several.
            one_request=previous is None and sarvam.is_one_request(text),
        )
    except sarvam.SarvamError:
        return unavailable()

    if turn is None:
        return await reply("failed", NOT_UNDERSTOOD)
    meta.model_output = turn.model_dump(mode="json")
    if isinstance(turn, ToolCallsTurn):
        return await executor.execute(
            db,
            user,
            request_id=request_id,
            calls=[(c.tool, c.args) for c in turn.tool_calls],
            source="llm",
            allowed=allowed,
            refs=refs.ids,
            meta=meta,
        )
    if isinstance(turn, ClarifyTurn):
        return await reply("clarify", _plain(turn.question))
    if isinstance(turn, AnswerTurn):
        return await reply("answer", _plain(turn.answer))
    return await reply("unsupported", UNSUPPORTED)

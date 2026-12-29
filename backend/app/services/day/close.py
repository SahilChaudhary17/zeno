"""Close the day: a scripted talk. The backend asks the questions and works out the numbers.

The stored replies say which step is next, so a talk that was left can be picked up again.
Every write goes through the executor. A model is only asked to read which leftover tasks the
user meant, and to shorten tomorrow's priority into a title.
"""

import re
import uuid
from datetime import date, timedelta
from typing import get_args

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.custom_types.close_day import CloseDayAnswer, CloseDayReply, Postcard, Step
from app.custom_types.companion import ToolCallsTurn
from app.custom_types.day import TaskOut
from app.custom_types.tools import CompanionResponse, TurnMeta
from app.errors.exceptions import BadRangeError, RateLimitedError
from app.orm import day_queries as queries
from app.orm.models import CompanionTurn, ReadingLog, User
from app.services.companion import context, orchestrator, prompt_builder
from app.services.day import service as day_service
from app.services.day.clock import closing_date, day_began
from app.services.limits import service as limits
from app.services.sarvam import client as sarvam
from app.services.tools import executor

STEPS: tuple[Step, ...] = get_args(Step)
NAMED = 5  # leftovers read out; the rest are counted
LEFTOVER_TOOLS = frozenset({"task.update", "task.delete", "task.complete"})
TOMORROW_TOOLS = frozenset({"task.create"})

# Replies that are not the answer. Speech comes with politeness around them.
SKIP = re.compile(
    r"^((i('d| would)? )?(like|want) to |i'll |let'?s |can we |please )?"
    r"(skip|pass|next)( (that|this|it))?( one| question)?( please)?$|"
    r"^(no|nope|nothing|none|no thanks|not today|leave (it|them)|keep (it|them)|"
    r"nahi|nahin|kuch nahi|नहीं|कुछ नहीं|छोड़ो|रहने दो)( this| that| it| one)?$",
    re.IGNORECASE,
)
# "... and skip the rest", at the end of a reply: what came before it is still the answer.
FINISH = re.compile(
    r"([ ,.]+(and|so|then))?[ ,.]*\b(please )?("
    r"skip (all|everything|the rest|the remaining)"
    r"( (of )?(the |these |my )?((future|remaining|other|next) )?(questions|steps|it|this))?"
    r"( and)?( just)?( close (the|my) day)?"
    r"|(just |and )close (the|my) day( now)?"
    r"|(बाकी|बाक़ी) (सब )?(छोड़|स्किप) ?(दो|करो|दीजिए)?"
    r")[ .!।]*$",
    re.IGNORECASE,
)
# A request made in the middle of the questions is carried out, and the question asked again.
ASIDE = re.compile(r"\b(remind me|set (a|an) (reminder|alarm))\b|याद दिला", re.IGNORECASE)
ASK = {
    "grateful": "What are you grateful for today?",
    "day": "How did the day go?",
    "tomorrow": "What's the one thing that matters tomorrow?",
}
RESUMING = "Picking up where you left off."
NOT_CAUGHT = "I didn't catch which ones."
ALREADY = "You've already closed that day. Here's your postcard."


async def _open_tasks(db: AsyncSession, user_id: int, day: date) -> list[TaskOut]:
    return [
        TaskOut(
            id=t.id,
            date=t.date,
            title=t.title,
            top_three=t.top_three,
            done=False,
            estimate_minutes=t.estimate_minutes,
            category=t.category,
        )
        for t in await queries.tasks(db, user_id, day)
        if t.completed_at is None
    ]


def _leftover_question(tasks: list[TaskOut]) -> str:
    names = [t.title for t in tasks[:NAMED]]
    if len(tasks) > NAMED:
        names.append(f"{len(tasks) - NAMED} more")
    listed = names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"
    return f"Still open: {listed}. Move them to tomorrow, drop them, or did you finish any?"


def _question(step: Step, leftovers: list[TaskOut]) -> str:
    return _leftover_question(leftovers) if step == "leftovers" else ASK[step]


def _after(step: Step) -> Step | None:
    rest = STEPS[STEPS.index(step) + 1 :]
    return rest[0] if rest else None


def _reply(response: CompanionResponse, day: date, leftovers: list[TaskOut]) -> CloseDayReply:
    step = (response.flow or "close_day:done").split(":")[1]
    return CloseDayReply.model_validate(
        {"response": response, "date": day, "step": step, "leftovers": leftovers}
    )


async def _left_at(db: AsyncSession, user: User, day: date) -> Step | None:
    """The question still waiting from an unfinished talk about `day`."""
    flow = CompanionTurn.response_json["flow"].as_string()
    last = await db.scalar(
        select(flow)
        .where(
            CompanionTurn.user_id == user.id,
            CompanionTurn.created_at >= day_began(user.timezone, day),
            flow.in_([f"close_day:{s}" for s in (*STEPS, "done")]),
        )
        .order_by(CompanionTurn.id.desc())
        .limit(1)
    )
    # "done" on an open day means the close was undone: start over.
    return next((s for s in STEPS if last == f"close_day:{s}"), None)


async def start(db: AsyncSession, user: User, request_id: str) -> CloseDayReply:
    day = closing_date(user.timezone)
    leftovers = await _open_tasks(db, user.id, day)
    if (stored := await executor.stored_response(db, user.id, request_id)) is not None:
        return _reply(stored, day, leftovers)
    if await queries.day_closed(db, user.id, day):
        text, flow = ALREADY, "close_day:done"
    else:
        left = await _left_at(db, user, day)
        step: Step = left or "leftovers"
        if step == "leftovers" and not leftovers:
            step = "grateful"
        text, flow = _question(step, leftovers), f"close_day:{step}"
        if left:
            text = f"{RESUMING} {text}"
    response = await executor.record_reply(
        db,
        user,
        request_id=request_id,
        outcome="answer",
        reply_text=text,
        meta=TurnMeta(),
        flow=flow,
    )
    return _reply(response, day, leftovers)


async def _ui(
    db: AsyncSession, user: User, request_id: str, tool: str, **args: object
) -> CompanionResponse:
    """A write the user made by answering. The id is derived, so a retry writes nothing twice."""
    return await executor.execute(
        db,
        user,
        request_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{request_id}:{tool}")),
        calls=[(tool, args)],
        source="ui",
    )


async def _model(
    db: AsyncSession,
    user: User,
    request_id: str,
    text: str,
    *,
    step: Step,
    day: date,
    allowed: frozenset[str],
) -> CompanionResponse | None:
    """Ask the model which of `allowed` the answer meant, and run that. None if it named none."""
    snapshot, refs = await context.build(db, user)
    snapshot["closing"] = {
        "question": step,
        "date": day.isoformat(),
        "tomorrow": (day + timedelta(days=1)).isoformat(),
    }
    await db.commit()  # hand the connection back: a model call can take seconds
    turn = await orchestrator.ask_model(
        prompt_builder.system_prompt(),
        prompt_builder.user_prompt(snapshot, text),
        prompt_builder.tool_definitions(allowed),
        passes=sarvam.passes_for(text),
    )
    if not isinstance(turn, ToolCallsTurn):
        return None
    return await executor.execute(
        db,
        user,
        request_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{request_id}:model")),
        calls=[(c.tool, c.args) for c in turn.tool_calls],
        source="llm",
        allowed=allowed,
        refs=refs.ids,
    )


async def _write(
    db: AsyncSession, user: User, data: CloseDayAnswer, text: str
) -> CompanionResponse | None:
    rid, day = data.request_id, data.date
    if data.step == "grateful":
        return await _ui(db, user, rid, "gratitude.add", text=text, date=day.isoformat())
    if data.step == "day":
        return await _ui(db, user, rid, "journal.write", text=text, date=day.isoformat())
    allowed = LEFTOVER_TOOLS if data.step == "leftovers" else TOMORROW_TOOLS
    try:
        done = await _model(db, user, rid, text, step=data.step, day=day, allowed=allowed)
    except sarvam.SarvamError:
        done = None
        if data.step == "leftovers":
            raise
    if done is None and data.step == "tomorrow" and len(text) <= 120:
        # No model needed to keep a short answer as it was said.
        tomorrow = (day + timedelta(days=1)).isoformat()
        return await _ui(db, user, rid, "task.create", title=text, date=tomorrow, top_three=True)
    return done


async def _finish(db: AsyncSession, user: User, request_id: str, day: date) -> str:
    await _ui(db, user, request_id, "day.close", date=day.isoformat())
    card = await postcard(db, user, day)
    return (
        f"Day closed. {card.tasks_done} of {card.tasks_total} tasks, "
        f"{card.habits_done} of {card.habits_total} habits, and a score of {card.score}."
    )


async def answer(db: AsyncSession, user: User, data: CloseDayAnswer) -> CloseDayReply:
    """Save one answer and ask the next question."""
    uid, day, step = user.id, data.date, data.step
    closing = closing_date(user.timezone)
    if not closing - timedelta(days=1) <= day <= closing + timedelta(days=1):
        raise BadRangeError
    if (stored := await executor.stored_response(db, uid, data.request_id)) is not None:
        return _reply(stored, day, await _open_tasks(db, uid, day))
    if await queries.day_closed(db, uid, day):
        response = await executor.record_reply(
            db,
            user,
            request_id=data.request_id,
            outcome="answer",
            reply_text=ALREADY,
            meta=TurnMeta(transcript=data.text),
            flow="close_day:done",
        )
        return _reply(response, day, [])

    text, finish = data.text, False
    if text and (ending := FINISH.search(text)):
        text, finish = text[: ending.start()].strip(" ,."), True
    if text and SKIP.match(text.strip(" .!।")):
        text = None
    aside = bool(text and ASIDE.search(text))
    # Only these can ask a model.
    if text and (aside or step in ("leftovers", "tomorrow")):
        if not await limits.take_companion_call(db):
            raise RateLimitedError
    said: list[str] = []
    done: CompanionResponse | None = None
    failed = False
    if text:
        try:
            if aside:
                done = await orchestrator.run_text(
                    db,
                    user,
                    request_id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{data.request_id}:aside")),
                    text=text,
                )
            else:
                done = await _write(db, user, data, text)
        except sarvam.SarvamError as error:
            said.append(orchestrator.BUSY if error.busy else orchestrator.UNAVAILABLE)
            failed = True
        else:
            if done is not None:
                said.append(done.reply_text)

    leftovers = await _open_tasks(db, uid, day)
    following = None if finish else _after(step)
    if aside and not finish:
        following = step  # not an answer, so the question still stands
    # Stay on the leftovers until none are open or the user passes.
    elif step == "leftovers" and text and leftovers and not finish:
        following = "leftovers"
        if done is None and not failed:
            said.append(NOT_CAUGHT)
    elif done is None and text and step == "tomorrow" and not finish:
        following, failed = "tomorrow", True
        said = said or ["That was too long for one priority. Say it shorter."]

    if following:
        if not (failed and step == "leftovers"):
            said.append(_question(following, leftovers))
    else:
        said.append(await _finish(db, user, data.request_id, day))
    response = await executor.record_reply(
        db,
        user,
        request_id=data.request_id,
        outcome="answer",
        reply_text=" ".join(said),
        meta=TurnMeta(transcript=data.text),
        flow=f"close_day:{following or 'done'}",
        executed=done.executed if done else None,
        rejected=done.rejected if done else None,
        batch_id=done.batch_id if done else None,
        # Beside a list of changes the chat shows only this, so it carries what comes next.
        follow_up=" ".join(said[1:]) if done and done.executed else None,
    )
    return _reply(response, day, leftovers)


async def postcard(db: AsyncSession, user: User, day: date) -> Postcard:
    snap = await day_service.snapshot(db, user, day)
    pages = await db.scalar(
        select(func.sum(ReadingLog.pages)).where(
            ReadingLog.user_id == user.id, ReadingLog.date == day
        )
    )
    return Postcard(
        date=day,
        closed=snap.closed,
        tasks_done=sum(1 for t in snap.tasks if t.done),
        tasks_total=len(snap.tasks),
        habits_done=sum(1 for h in snap.habits if day in h.done_dates),
        habits_total=sum(1 for h in snap.habits if h.due or day in h.done_dates),
        focus_minutes=snap.focus.minutes,
        blocks=len(snap.blocks),
        water=snap.water.value,
        water_target=snap.water.target,
        steps=snap.steps.value,
        pages_read=pages or 0,
        spent_minor=snap.money.spent_minor,
        currency=snap.money.currency,
        gratitude=[g.text for g in snap.gratitude],
        score=snap.score,
        streak=snap.streak.current,
    )

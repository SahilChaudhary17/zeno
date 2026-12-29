"""Offline stand-in for Sarvam (`SARVAM_MOCK=1`): a small rule parser, not a language model.

It returns the same JSON contract as the real model, so the validation path is identical.
It understands only the common phrasings below.
"""

import json
import re
from datetime import date, timedelta
from typing import Any

TRANSCRIPT = "I drank two glasses of water and remind me to buy milk tomorrow"

_NUMBERS = {w: i + 1 for i, w in enumerate("one two three four five six seven eight".split())}
_NUMBERS |= {"a": 1, "an": 1}
_WEEK = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
_WEEKDAY = r"\b(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?s?\b"
_NUM = r"(\d+|" + "|".join(_NUMBERS) + r")"
_EXPENSE_WORDS = {
    "food": r"coffee|lunch|dinner|breakfast|snack|food|groceries|tea|pizza",
    "transport": r"taxi|uber|bus|train|metro|fuel|petrol|cab",
    "health": r"pharmacy|doctor|medicine|gym",
    "entertainment": r"movie|cinema|concert|game",
    "bills": r"rent|electricity|internet|phone bill",
}


_CATEGORY_WORDS = {
    "work": r"meeting|standup|stand-up|review|sync|interview|1:1|client|project|sprint|demo",
    "health": r"gym|doctor|dentist|yoga|run|workout|hospital|physio|therapy",
    "family": r"birthday|mom|dad|family|anniversary|wedding|kids|dinner with",
    "money": r"bill|bank|tax|rent|payment|insurance|salary",
    "trips": r"flight|trip|hotel|train|travel|airport|check-in",
    "me": r"holiday|festival|haircut|movie|day off|diwali|christmas|new year",
}


def categorise(title: str) -> str | None:
    """A category from words in an event title, like the model's guess."""
    t = title.lower()
    return next((c for c, words in _CATEGORY_WORDS.items() if re.search(rf"\b({words})", t)), None)


def _num(word: str) -> int:
    return _NUMBERS.get(word.lower(), 0) or int(word)


def triage(text: str) -> dict[str, float]:
    t = text.lower().strip()
    scores = dict.fromkeys(("plan", "log", "note", "question", "chitchat", "unsupported"), 0.02)
    if re.fullmatch(r"(hi|hello|hey|thanks|thank you|good (morning|night|evening))[ .!]*", t):
        scores["chitchat"] = 0.97
        return scores
    if re.search(r"\?$|^(what|when|how|am i|do i)\b", t):
        scores["question"] = 0.95
        return scores
    if re.search(
        r"\b(move|moved|push|add|remind|schedule|block|buy|need to|sync|refresh|"
        r"delete|remove|cancel|late|plan|stop tracking|rename|archive|a week|timer|pomodoro|"
        r"(?:mon|tues|wednes|thurs|fri|satur|sun)days?)\b",
        t,
    ):
        scores["plan"] = 0.92
    if re.search(
        r"\b(drank|water|read|walked|steps|spent|paid|bucks|dollars|rupees|feel\w*|"
        r"done|finished|did|called|watered|slept|saved|ate|untick|didn'?t|felt|mood|reopen|"
        r"completed?|reached|achieved|back from|"
        r"(?:today|day|yesterday) was)\b|[$€£₹]",
        t,
    ):
        scores["log"] = 0.92
    if re.search(r"\b(note|grateful|thankful)\b", t):
        scores["note"] = 0.92
    if re.search(r"\bat \d|\bmeeting\b", t):
        scores["plan"] = 0.9
    if max(scores.values()) < 0.5:
        scores["unsupported"] = 0.8
    return scores


def _clock(hour: str, minute: str | None, ampm: str | None) -> str:
    h = int(hour) % 24
    if ampm == "pm" and h < 12:
        h += 12
    elif ampm == "am" and h == 12:
        h = 0
    elif not ampm and 1 <= h <= 7:
        h += 12
    return f"{h:02d}:{int(minute or 0):02d}"


def _find(rows: list[dict[str, Any]], words: str) -> dict[str, Any] | None:
    wanted = {w for w in re.findall(r"[a-z]+", words.lower()) if len(w) > 2}
    wanted -= {"the", "task", "block", "with", "for"}
    best, score = None, 0
    for row in rows:
        title = str(row.get("title") or row.get("name", "")).lower()
        hits = sum(1 for w in wanted if w in title)
        if hits > score:
            best, score = row, hits
    return best


def _clauses(text: str) -> list[str]:
    parts = re.split(
        r"[,;]|(?<!\d)\.|\bthen\b|\band\b(?=\s+(?:i\b|remind|add|read|drank|spent|paid|walked|"
        r"note|move|drop|buy|finished|done|delete|feeling))",
        text,
        flags=re.I,
    )
    return [p.strip(" .!") for p in parts if p.strip(" .!")]


def _call(tool: str, **args: Any) -> dict[str, Any]:
    return {"tool": tool, "args": args}


def _next(today: date, weekday: str) -> date:
    """A weekday name means the next such day after today: a week on for today's own name."""
    return today + timedelta(days=(_WEEK.index(weekday[:3]) - today.weekday() - 1) % 7 + 1)


def _move_task(c: str, snap: dict[str, Any]) -> dict[str, Any] | str | None:
    """ "move friday's gym task to monday": the open task, by its day when one is named."""
    m = re.match(rf"(?:move|push) (?:the |my )?(.+?) to ({_WEEKDAY}|today|tomorrow)$", c)
    if not m:
        return None
    today = date.fromisoformat(snap["today"])
    days = {"today": today, "tomorrow": today + timedelta(days=1)}
    to = days.get(m[2]) or _next(today, m[2])
    open_tasks = [t for t in snap["tasks"] if not t["done"]]
    if named := re.search(_WEEKDAY, m[1]):
        on = _next(today, named[0]).isoformat()
        open_tasks = [t for t in open_tasks if t["date"] == on]
    if task := _find(open_tasks, re.sub(_WEEKDAY + r"(?:'s)?", "", m[1])):
        return _call("task.update", task_ref=task["ref"], date=to.isoformat())
    return f"I can't find “{m[1]}” in your tasks. Which one?"


_DONE = r"(?:successfully )?(?:completed|complete|done|reached|achieved|finished|over)"


def _goals_and_trips(c: str, snap: dict[str, Any]) -> dict[str, Any] | str | None:
    """ "mark my 10k goal as completed", "reopen the 10k goal", "back from the Goa trip"."""
    goals, trips = snap.get("goals", []), snap.get("trips", [])
    if m := re.match(r"(?:delete|remove|drop) (?:the |my )?(.+?) goal$", c):
        goal = _find(goals, m[1])
        return _call("goal.delete", goal_ref=goal["ref"]) if goal else f"Which goal is {m[1]}?"
    if m := re.match(r"(?:reopen|undo|unmark) (?:the |my )?(.+?) goal$", c):
        goal = _find([g for g in goals if g["completed_on"]], m[1])
        return _call("goal.reopen", goal_ref=goal["ref"]) if goal else f"Which goal is {m[1]}?"
    if m := re.match(
        rf"(?:mark |set )?(?:the |my )?(.+?) goal (?:as |is )?{_DONE}$|"
        rf"(?:reached|achieved|completed|finished) (?:the |my )?(.+?) goal$",
        c,
    ):
        name = m[1] or m[2]
        goal = _find([g for g in goals if not g["completed_on"]], name)
        return _call("goal.complete", goal_ref=goal["ref"]) if goal else f"Which goal is {name}?"
    if m := re.match(
        rf"(?:mark |set )?(?:the |my )?(.+?) trip (?:as |is )?{_DONE}$|"
        r"(?:am |we're |we are |i'm )?back from (?:the |my )?(.+?)(?: trip)?$",
        c,
    ):
        name = m[1] or m[2]
        trip = _find([t for t in trips if not t["completed_on"]], name)
        return _call("trip.complete", event_ref=trip["ref"]) if trip else f"Which trip is {name}?"
    if m := re.match(r"(?:reopen|unmark) (?:the |my )?(.+?) trip$", c):
        trip = _find([t for t in trips if t["completed_on"]], m[1])
        return _call("trip.reopen", event_ref=trip["ref"]) if trip else f"Which trip is {m[1]}?"
    return None


_TIMER = r"(?:the |my )?(?:focus |pomodoro )?timer"


def _timer(c: str) -> dict[str, Any] | None:
    """ "start a 30 minute focus timer", "pause the timer", "add 5 minutes to the timer"."""
    minutes = r"(\d+)[ -]?min(?:ute)?s?"
    if m := re.match(
        rf"(?:start|set|begin) (?:a |an )?(?:{minutes} )?(?:focus |pomodoro )?(?:timer|pomodoro)"
        rf"(?: for {minutes})?$",
        c,
    ):
        length = m[1] or m[2]
        return _call("focus.start", minutes=int(length)) if length else _call("focus.start")
    if re.match(rf"pause {_TIMER}$", c):
        return _call("focus.pause")
    if re.match(rf"(?:resume|continue|unpause) {_TIMER}$", c):
        return _call("focus.resume")
    if re.match(rf"(?:cancel|discard) {_TIMER}$", c):
        return _call("focus.stop", save=False)
    if re.match(rf"(?:stop|end|finish) {_TIMER}$", c):
        return _call("focus.stop")
    if m := re.match(rf"(add|take off|remove) {minutes} (?:to|from) {_TIMER}$", c):
        sign = 1 if m[1] == "add" else -1
        return _call("focus.update", add_minutes=sign * int(m[2]))
    if m := re.match(rf"(?:make|set|change) {_TIMER} (?:to )?{minutes}$", c):
        return _call("focus.update", minutes=int(m[1]))
    return None


def _planner(c: str, snap: dict[str, Any], iso: str) -> dict[str, Any] | str | None:
    """Phrasings for the planner pages."""
    if timer := _timer(c):
        return timer
    if re.match(r"plan my day", c):
        return _call("day.plan", date=iso)
    if found := _goals_and_trips(c, snap):
        return found
    if found := _move_task(c, snap):
        return found
    if m := re.match(
        r"(?:reopen|(?:didn'?t|did not|haven'?t) (?:actually )?finish(?:ed)?|not done with) "
        r"(?:the |my )?(.+?)(?: task)?(?: after all)?$",
        c,
    ):
        task = _find([t for t in snap["tasks"] if t["done"]], m[1])
        return _call("task.uncomplete", task_ref=task["ref"]) if task else f"Which task is {m[1]}?"
    if m := re.match(
        r"(?:stop tracking (?:the |my )?(.+?)(?: habit)?|(?:drop|archive|remove) (?:the |my )?(.+?)"
        r" habit)$",
        c,
    ):
        name = m[1] or m[2]
        habit = _find(snap["habits"], name)
        return (
            _call("habit.archive", habit_ref=habit["ref"]) if habit else f"Which habit is {name}?"
        )
    if m := re.match(
        r"(?:untick (?:the |my )?(.+?)|"
        r"(?:didn'?t|did not) (?:do |go for |go to )?(?:the |my )?(.+?))"
        r"(?: habit)?(?: after all)?$",
        c,
    ):
        name = m[1] or m[2]
        habit = _find(snap["habits"], name)
        if not habit:
            return f"Which habit is {name}?"
        return _call("habit.unlog", habit_ref=habit["ref"], date=snap["today"])
    if m := re.match(
        rf"(?:make |set |do )?(?:the |my )?(.+?)(?: habit)? on ((?:{_WEEKDAY}).*)$", c
    ):
        days = [d[:3] for d in re.findall(_WEEKDAY, m[2])]
        if (habit := _find(snap["habits"], m[1])) and days:
            return _call(
                "habit.update", habit_ref=habit["ref"], weekdays=sorted(set(days), key=_WEEK.index)
            )
    if m := re.match(r"rename (?:the |my )?(.+?)(?: habit)? to (.+)", c):
        habit = _find(snap["habits"], m[1])
        if not habit:
            return f"Which habit is {m[1]}?"
        return _call("habit.update", habit_ref=habit["ref"], name=m[2].strip().capitalize()[:40])
    if m := re.match(r"(?:make |set )?(?:the |my )?(.+?)(?: habit)? (\d) (?:days|times) a week", c):
        if habit := _find(snap["habits"], m[1]):
            return _call("habit.update", habit_ref=habit["ref"], target_per_week=int(m[2]))
    if m := re.match(r"add (.+?) to (?:the |my )?(groceries|grocery list|chores)", c):
        name = "chores" if m[2] == "chores" else "groceries"
        return _call("list.add", list=name, text=m[1].capitalize())
    if m := re.match(r"(?:watered|water) the (.+)", c):
        plant = _find(snap["plants"], m[1])
        return _call("plant.water", plant_ref=plant["ref"]) if plant else f"Which plant is {m[1]}?"
    if m := re.match(r"(?:called|spoke to|spoke with) (\w+)", c):
        person = _find(snap["people"], m[1])
        return _call("person.called", person_ref=person["ref"]) if person else None
    if m := re.match(r"(?:saved|put) (\d+(?:\.\d+)?) (?:in|into) (?:the |my )?(.+?)(?: jar)?$", c):
        if jar := _find(snap["jars"], m[2]):
            return _call("jar.deposit", jar_ref=jar["ref"], amount_minor=round(float(m[1]) * 100))
        return f"I can't find a jar called {m[2]}. Which one?"
    if m := re.match(r"(?:add |new )?goal:? (.+)", c):
        return _call("goal.create", name=m[1].capitalize())
    clock = r"(\d{1,2})(?:[:.](\d\d))?"
    if m := re.match(rf"slept (?:from )?{clock} (?:to|till|until) {clock}", c):
        bed = int(m[1])
        bed += 12 if 7 <= bed <= 11 else 0
        return _call(
            "sleep.log",
            date=snap["today"],
            bed=f"{bed % 24:02d}:{int(m[2] or 0):02d}",
            wake=f"{int(m[3]):02d}:{int(m[4] or 0):02d}",
        )
    return None


def _parse(clause: str, snap: dict[str, Any]) -> dict[str, Any] | str | None:
    if re.search(r"\b(sync|refresh)\b.*\bcalendar\b|\bcalendar\b.*\b(sync|refresh)", clause, re.I):
        return _call("calendar.sync")
    """A call, a clarifying question, or None when the clause isn't understood."""
    c = clause.lower()
    today = date.fromisoformat(snap["today"])
    day = today + timedelta(days=1) if "tomorrow" in c else today
    c = re.sub(r"^(?:(?:hey zeno|and|also|then|so|actually|today|tomorrow|i)\b[ ,]*)+", "", c)
    c = c.strip()
    iso = day.isoformat()
    if found := _planner(c, snap, iso):
        return found
    clock = r"(\d{1,2})(?::(\d\d))?\s*(am|pm)?"
    if m := re.match(rf"(?:block|schedule) {clock} (?:to|-|till|until) {clock}(?: for (.+))?", c):
        return _call(
            "block.create",
            title=(m[7] or "Focus").capitalize(),
            date=iso,
            start=_clock(m[1], m[2], m[3] or m[6]),
            end=_clock(m[4], m[5], m[6]),
            kind="focus",
        )

    if m := re.search(rf"{_NUM}\s+(?:glass|glasses|cup|cups)\s+(?:of\s+)?water", c):
        return _call("water.add", glasses=_num(m[1]))
    if re.search(r"\bdrank\b.*\bwater\b", c):
        return _call("water.add", glasses=1)
    if m := re.search(r"(\d[\d ]*)\s*steps", c):
        return _call("steps.set", count=int(m[1].replace(" ", "")), date=today.isoformat())
    if m := re.search(rf"read\s+{_NUM}\s+pages", c):
        if not snap["book"]:
            return "Which book are you reading, and how many pages is it?"
        return _call(
            "reading.log_pages",
            book_ref=snap["book"]["ref"],
            pages=_num(m[1]),
            date=today.isoformat(),
        )
    money = re.search(
        r"(?:[$€£₹]\s*(\d+(?:\.\d+)?))|(\d+(?:\.\d+)?)\s*(?:bucks|dollars|rupees|rs\b|pounds|euros)",
        c,
    ) or re.search(r"(?:spent|paid)\s+(\d+(?:\.\d+)?)", c)
    if money:
        amount = float(next(g for g in money.groups() if g))
        label = c.replace(money[0], " ")
        label = re.sub(r"\b(spent|paid|on|for|was|is|cost|just)\b", " ", label)
        label = " ".join(label.split()) or "spend"
        category = next((k for k, p in _EXPENSE_WORDS.items() if re.search(p, c)), "other")
        return _call(
            "expense.add",
            amount_minor=round(amount * 100),
            label=label.capitalize()[:60],
            category=category,
            date=today.isoformat(),
        )
    yesterday = (today - timedelta(days=1)).isoformat()
    when = yesterday if "yesterday" in c else today.isoformat()
    if re.search(r"\b(?:clear|remove|delete|undo) (?:my |the )?mood\b", c):
        return _call("mood.clear", date=when)
    mood = r"(good|great|okay|ok|fine|low|down|rough|awful)"
    said = rf"feel(?:ing)?\s+{mood}|felt\s+{mood}|(?:^|\bday |\byesterday )was\s+{mood}"
    if m := re.search(said, c):
        word = next(g for g in m.groups() if g)
        value = {"great": "good", "ok": "okay", "fine": "okay", "down": "low", "awful": "rough"}
        return _call("mood.set", value=value.get(word, word), date=when)
    if m := re.match(r"(?:note|make a note)\s*(?:that|:)?\s+(.+)", c):
        return _call("note.add", text=m[1].capitalize())
    if m := re.search(r"(?:grateful|thankful) for\s+(.+)", c):
        return _call("gratitude.add", text=m[1].capitalize(), date=today.isoformat())
    if m := re.search(r"(?:running|i'm|am)?\s*(\d+)\s*(?:min\w*)?\s*late", c):
        return _call(
            "block.shift", date=today.isoformat(), minutes=int(m[1]), from_time=snap["now"]
        )
    if m := re.search(
        r"(?:move\s+)?(.+?)\s+(?:moved\s+)?to\s+(\d{1,2})(?:[:.](\d\d))?\s*(am|pm)?\s*"
        r"(?:today|tomorrow)?$",
        c,
    ):
        if "move" in c:
            block = _find(snap["blocks"], m[1])
            if not block:
                return f"I can't find “{m[1].replace('move', '').strip()}” on your day. Which one?"
            return _call("block.update", block_ref=block["ref"], start=_clock(m[2], m[3], m[4]))
    if m := re.match(r"(?:delete|remove|cancel)\s+(.+)", c):
        if block := _find(snap["blocks"], m[1]):
            return _call("block.delete", block_ref=block["ref"])
        if task := _find(snap["tasks"], m[1]):
            return _call("task.delete", task_ref=task["ref"])
        return f"I can't find “{m[1]}”. Which one did you mean?"
    if m := re.match(r"(?:done with|finished|completed|did|done)\s+(.+)", c):
        if habit := _find(snap["habits"], m[1]):
            return _call("habit.log", habit_ref=habit["ref"], date=today.isoformat())
        if task := _find([t for t in snap["tasks"] if not t["done"]], m[1]):
            return _call("task.complete", task_ref=task["ref"])
        return f"I can't find “{m[1]}”. Which one did you finish?"
    if m := re.match(
        r"(?:add |schedule |put )?(.+?)\s+at\s+(\d{1,2})(?:[:.](\d\d))?\s*(am|pm)?\s*"
        r"(?:today|tomorrow)?$",
        c,
    ):
        start = _clock(m[2], m[3], m[4])
        end = f"{min(int(start[:2]) + 1, 23):02d}:{start[3:]}"
        title = m[1].replace("tomorrow", "").strip().capitalize()
        return _call("block.create", title=title, date=iso, start=start, end=end, kind="event")
    if m := re.match(r"(?:remind me to|add task|add a task to|todo|need to)\s+(.+)", c) or re.match(
        r"((?:buy|call|email|send|pay|book)\s+.+)", c
    ):
        title = re.sub(r"\s*\b(tomorrow|today)\b", "", m[1]).strip()
        return _call("task.create", title=title.capitalize(), date=iso)
    return None


def _calendar_answer(snap: dict[str, Any]) -> str:
    google = snap["google_calendar"]
    if not google["connected"]:
        return "Your Google Calendar isn't connected. You can connect it in Settings."
    if google["needs_reconnect"]:
        return "Zeno lost access to your Google Calendar. Reconnect it in Settings."
    when = google["last_synced"] or "not yet"
    return f"Your Google Calendar is connected. Last synced {when}."


def _answer(snap: dict[str, Any], text: str = "") -> str:
    if re.search(r"\bgoogle\b|\bcalendar\b.*\b(connected|synced?)\b", text, re.I):
        return _calendar_answer(snap)
    open_tasks = [t["title"] for t in snap["tasks"] if not t["done"] and t["date"] == snap["today"]]
    ahead = [b for b in snap["blocks"] if b["date"] == snap["today"] and b["end"] > snap["now"]]
    parts = []
    if ahead:
        parts.append(f"Next is {ahead[0]['title']} at {ahead[0]['start']}.")
    if open_tasks:
        parts.append(f"{len(open_tasks)} task(s) left: {', '.join(open_tasks[:3])}.")
    return " ".join(parts) or "Nothing left on your list today."


def _follow_up(
    text: str, history: list[dict[str, Any]], snap: dict[str, Any]
) -> dict[str, Any] | None:
    """ "make it 8" about the block this conversation last touched."""
    m = re.match(
        r"(?:actually )?(?:make|move) (?:it|that) (?:to )?(\d{1,2})(?::(\d\d))?\s*(am|pm)?", text
    )
    if not m:
        return None
    blocks = {b["ref"]: b for b in snap["blocks"]}
    for entry in reversed(history):
        for item in reversed(entry.get("done", [])):
            ref = item.get("ref")
            if isinstance(ref, str) and ref in blocks:
                # A bare hour stays in the same half of the day as the block.
                ampm = m[3] or ("pm" if blocks[ref]["start"] >= "12" else None)
                return _call("block.update", block_ref=ref, start=_clock(m[1], m[2], ampm))
    return None


def _closing(text: str, snap: dict[str, Any]) -> list[dict[str, Any]]:
    """The answers to the two close-the-day questions that need reading."""
    closing = snap["closing"]
    if closing["question"] == "tomorrow":
        title = re.sub(
            r"^(?:i (?:want|need|have) to|tomorrow)[ ,]+", "", text.strip(" .!"), flags=re.I
        )
        return [_call("task.create", title=title[:120], date=closing["tomorrow"], top_three=True)]
    open_tasks = [t for t in snap["tasks"] if not t["done"] and t["date"] == closing["date"]]
    found: list[dict[str, Any]] = []
    for clause in _clauses(text):
        words = clause.lower()
        named = _find(open_tasks, words)
        every = re.search(r"\b(all|them|everything)\b", words)
        for task in open_tasks if every else [named] if named else []:
            if re.search(r"\b(drop|delete|remove|cancel)", words):
                found.append(_call("task.delete", task_ref=task["ref"]))
            elif re.search(r"\b(did|done|finished|completed)\b", words):
                found.append(_call("task.complete", task_ref=task["ref"]))
            elif re.search(r"\b(move|push|tomorrow)\b", words):
                found.append(_call("task.update", task_ref=task["ref"], date=closing["tomorrow"]))
    return found


def complete(user_json: str) -> str:
    data = json.loads(user_json)
    snap, text = data["snapshot"], data["utterance"]
    if "closing" in snap:
        meant = _closing(text, snap)
        return json.dumps(
            {"type": "tool_calls", "tool_calls": meant} if meant else {"type": "unsupported"}
        )
    if triage(text)["question"] > 0.5:
        return json.dumps({"type": "answer", "answer": _answer(snap, text)[:400]})
    calls: list[dict[str, Any]] = []
    questions: list[str] = []
    if found := _follow_up(text.lower(), data.get("history", []), snap):
        return json.dumps({"type": "tool_calls", "tool_calls": [found]})
    for clause in _clauses(text):
        if re.search(r"\b(top priority|most important)\b", clause, re.I):
            if calls and calls[-1]["tool"] == "task.create":
                calls[-1]["args"]["top_three"] = True
                continue
        result = _parse(clause, snap)
        if isinstance(result, str):
            questions.append(result)
        elif result:
            calls.append(result)
    if calls:
        return json.dumps({"type": "tool_calls", "tool_calls": calls[:40]})
    if questions:
        return json.dumps({"type": "clarify", "question": questions[0][:200]})
    return json.dumps({"type": "unsupported"})

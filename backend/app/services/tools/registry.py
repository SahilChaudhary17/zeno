"""The only definition of tools (AGENTS.md §8.3.1). Mirror every change in §8.3.4."""

from app.custom_types.tools import Intent, Source, ToolArgs, ToolSpec
from app.services.tools.handlers import blocks, events, habits, health, money, notes, reading, tasks

TOOLS: dict[str, ToolSpec] = {}

_BOTH: frozenset[Source] = frozenset({"llm", "ui"})
_UI: frozenset[Source] = frozenset({"ui"})
_NONE: frozenset[Intent] = frozenset()


def _add(
    name: str,
    description: str,
    args_model: type[ToolArgs],
    handler: object,
    template: str,
    *,
    tier: int = 1,
    intents: tuple[Intent, ...] = (),
    sources: frozenset[Source] = _BOTH,
    max_per_turn: int = 8,
    version: int = 1,
) -> None:
    assert name not in TOOLS, name
    TOOLS[name] = ToolSpec(
        name=name,
        version=version,
        description=description,
        args_model=args_model,
        tier=tier,  # type: ignore[arg-type]
        handler=handler,  # type: ignore[arg-type]
        summary_template=template,
        intents=frozenset(intents),
        sources=sources,
        max_per_turn=max_per_turn,
    )


_add(
    "block.create",
    "Add a time block to the day.",
    blocks.BlockCreateArgs,
    blocks.block_create,
    "Added {title} {start}–{end}",
    intents=("plan",),
)
_add(
    "block.update",
    "Change a block's title, day or time.",
    blocks.BlockUpdateArgs,
    blocks.block_update,
    "Moved {title} to {start}–{end}",
    intents=("plan",),
)
_add(
    "block.delete",
    "Remove a block.",
    blocks.BlockDeleteArgs,
    blocks.block_delete,
    "Removed {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "block.shift",
    "Push every block from a time onward later by some minutes.",
    blocks.BlockShiftArgs,
    blocks.block_shift,
    "Shifted {count} block(s) by {minutes} min",
    intents=("plan",),
    max_per_turn=1,
)
_add(
    "task.create",
    "Add a task, optionally in the top three.",
    tasks.TaskCreateArgs,
    tasks.task_create,
    "Added task {title}",
    intents=("plan",),
)
_add(
    "task.update",
    "Edit a task's title, day, estimate, category or top-three flag.",
    tasks.TaskUpdateArgs,
    tasks.task_update,
    "Updated task {title}",
    intents=("plan",),
)
_add(
    "task.complete",
    "Mark a task done.",
    tasks.TaskRefArgs,
    tasks.task_complete,
    "Completed {title}",
    intents=("log",),
)
_add(
    "task.uncomplete",
    "Mark a done task as not done.",
    tasks.TaskRefArgs,
    tasks.task_uncomplete,
    "Reopened {title}",
    sources=_UI,
)
_add(
    "task.set_top_three",
    "Choose the top three tasks for a day.",
    tasks.SetTopThreeArgs,
    tasks.task_set_top_three,
    "Set top three for {date}",
    intents=("plan",),
    max_per_turn=1,
)
_add(
    "task.delete",
    "Delete a task.",
    tasks.TaskRefArgs,
    tasks.task_delete,
    "Deleted task {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "habit.create",
    "Start tracking a habit.",
    habits.HabitCreateArgs,
    habits.habit_create,
    "Started habit {name}",
    intents=("plan",),
)
_add(
    "habit.log",
    "Tick a habit for a day.",
    habits.HabitLogArgs,
    habits.habit_log,
    "Logged {name}",
    intents=("log",),
)
_add(
    "habit.unlog",
    "Untick a habit for a day.",
    habits.HabitLogArgs,
    habits.habit_unlog,
    "Unticked {name}",
    sources=_UI,
)
_add(
    "water.add",
    "Log glasses of water for today.",
    health.WaterAddArgs,
    health.water_add,
    "Logged {glasses} glass(es) of water",
    intents=("log",),
)
_add(
    "steps.set",
    "Set the step count for a day.",
    health.StepsSetArgs,
    health.steps_set,
    "Steps set to {count}",
    intents=("log",),
)
_add(
    "focus.log",
    "Log a finished focus session in minutes.",
    health.FocusLogArgs,
    health.focus_log,
    "Logged {minutes} min focus",
    intents=("log",),
)
_add(
    "mood.set",
    "Record how the day feels.",
    health.MoodSetArgs,
    health.mood_set,
    "Mood noted",
    intents=("log",),
    max_per_turn=1,
)
_add(
    "book.set_current",
    "Set the book being read.",
    reading.BookSetCurrentArgs,
    reading.book_set_current,
    "Now reading {title}",
    intents=("log",),
    max_per_turn=1,
)
_add(
    "reading.log_pages",
    "Log pages read in a book.",
    reading.ReadingLogArgs,
    reading.reading_log_pages,
    "Logged {pages} pages of {title}",
    intents=("log",),
)
_add(
    "expense.add",
    "Log an expense in the user's currency.",
    money.ExpenseAddArgs,
    money.expense_add,
    "Logged {amount} · {label}",
    intents=("log",),
)
_add(
    "expense.delete",
    "Delete an expense.",
    money.ExpenseDeleteArgs,
    money.expense_delete,
    "Deleted expense {label}",
    tier=2,
    intents=("log",),
)
_add(
    "bill.create",
    "Add a bill with a due date.",
    money.BillCreateArgs,
    money.bill_create,
    "Added bill {name} due {due_date}",
    intents=("plan",),
)
_add(
    "bill.mark_paid",
    "Mark a bill as paid.",
    money.BillRefArgs,
    money.bill_mark_paid,
    "Marked {name} paid",
    intents=("log",),
)
_add(
    "event.create",
    "Add an event, trip or birthday.",
    events.EventCreateArgs,
    events.event_create,
    "Added {title} on {date}",
    intents=("plan",),
)
_add(
    "event.delete",
    "Remove an event.",
    events.EventDeleteArgs,
    events.event_delete,
    "Removed {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "reminder.create",
    "Set a reminder for a future time.",
    events.ReminderCreateArgs,
    events.reminder_create,
    "I'll remind you: {text} at {at}",
    intents=("plan",),
)
_add(
    "note.add", "Save a note.", notes.NoteAddArgs, notes.note_add, "Saved a note", intents=("note",)
)
_add(
    "gratitude.add",
    "Add something the user is grateful for.",
    notes.GratitudeAddArgs,
    notes.gratitude_add,
    "Added to grateful-for",
    intents=("note",),
)
_add(
    "journal.write",
    "Save the day's journal entry (close-the-day flow).",
    notes.JournalWriteArgs,
    notes.journal_write,
    "Journal saved",
    max_per_turn=1,
)
_add(
    "day.close",
    "Close the day.",
    notes.DayCloseArgs,
    notes.day_close,
    "Day closed",
    sources=_UI,
    max_per_turn=1,
)

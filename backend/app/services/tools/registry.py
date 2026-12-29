"""The only definition of tools. Mirror every change in backend/TOOLS.md."""

from app.custom_types.tools import Intent, Source, ToolArgs, ToolSpec
from app.services.tools.handlers import (
    blocks,
    events,
    feedback,
    focus,
    goals,
    habits,
    health,
    lifestyle,
    lists,
    money,
    notes,
    people,
    reading,
    reviews,
    tasks,
)

TOOLS: dict[str, ToolSpec] = {}

_BOTH: frozenset[Source] = frozenset({"llm", "ui"})
_UI: frozenset[Source] = frozenset({"ui"})
_NONE: frozenset[Intent] = frozenset()

# What a tool is about, by the first part of its name. Only the tools of the topics a message
# touches are offered to the model, which keeps requests small and choices clear.
_TOPIC_NAMES = {
    "money": "expense bill jar trip",
    "health": "water steps sleep food workout mood yoga practice athlete",
    "schedule": "block event reminder day stop close_day",
    "tasks": "task habit focus goal milestone",
    "notes": "note gratitude journal review",
    "study": "book reading card subject",
    "home": "list meal chore plant person",
}
_TOPIC_OF = {prefix: topic for topic, names in _TOPIC_NAMES.items() for prefix in names.split()}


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
    max_per_turn: int = 20,
    version: int = 1,
    topic: str | None = None,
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
        topic=topic or _TOPIC_OF[name.split(".")[0]],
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
    "Edit a task: rename it, move it to another day, change its estimate or category, or "
    "star or unstar it for the top three.",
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
    "Reopen a done task, when it was not done after all.",
    tasks.TaskRefArgs,
    tasks.task_uncomplete,
    "Reopened {title}",
    intents=("log",),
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
    "Start tracking a habit: how many days a week, or which weekdays.",
    habits.HabitCreateArgs,
    habits.habit_create,
    "Started habit {name}",
    intents=("plan",),
)
_add(
    "habit.update",
    "Rename a habit, change how many days a week it aims for, or which weekdays.",
    habits.HabitUpdateArgs,
    habits.habit_update,
    "Updated habit {name}",
    intents=("plan",),
)
_add(
    "habit.archive",
    "Stop tracking a habit. Its past ticks are kept.",
    habits.HabitRefArgs,
    habits.habit_archive,
    "Stopped tracking {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "habit.log",
    "Tick a habit for a day. Only today or an earlier day.",
    habits.HabitLogArgs,
    habits.habit_log,
    "Logged {name}",
    intents=("log",),
)
_add(
    "habit.unlog",
    "Untick a habit for a day it was ticked, when it was not done after all.",
    habits.HabitLogArgs,
    habits.habit_unlog,
    "Unticked {name}",
    intents=("log",),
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
    "water.remove",
    "Take back glasses of water logged today by mistake.",
    health.WaterAddArgs,
    health.water_remove,
    "Removed {glasses} glass(es) of water",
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
    "Log focus time done without the focus timer, in minutes.",
    health.FocusLogArgs,
    health.focus_log,
    "Logged {minutes} min focus",
    intents=("log",),
)
# The focus timer: one at a time, seen by the app and the companion alike.
_TIMER: tuple[Intent, ...] = ("plan", "log")
_add(
    "focus.start",
    "Start the focus timer (a pomodoro) for some minutes. Replaces a timer already going.",
    focus.FocusStartArgs,
    focus.focus_start,
    "Focus timer started · {minutes} min",
    intents=_TIMER,
    max_per_turn=1,
)
_add(
    "focus.pause",
    "Pause the running focus timer.",
    focus.NoArgs,
    focus.focus_pause,
    "Focus timer paused · {left} min left",
    intents=_TIMER,
    max_per_turn=1,
)
_add(
    "focus.resume",
    "Carry on with the paused focus timer.",
    focus.NoArgs,
    focus.focus_resume,
    "Focus timer resumed · {left} min left",
    intents=_TIMER,
    max_per_turn=1,
)
_add(
    "focus.update",
    "Change the focus timer's length while it is going: `minutes` for a new whole length, or "
    "`add_minutes` to add time (below 0 takes it off). The time already focused is kept.",
    focus.FocusUpdateArgs,
    focus.focus_update,
    "Focus timer set to {minutes} min · {left} min left",
    intents=_TIMER,
    max_per_turn=1,
)
_add(
    "focus.stop",
    "Stop the focus timer early. The minutes focused so far are saved to the day unless "
    "`save` is false (cancel, discard).",
    focus.FocusStopArgs,
    focus.focus_stop,
    "Focus timer stopped{note}",
    intents=_TIMER,
    max_per_turn=1,
)
_add(
    "mood.set",
    "Record how a day felt: today or an earlier day this week. Replaces that day's mood.",
    health.MoodSetArgs,
    health.mood_set,
    "Mood noted: {value}",
    intents=("log",),
    max_per_turn=8,  # today and the 7 days before: "yesterday was rough, today is good"
)
_add(
    "mood.clear",
    "Remove the mood recorded for a day.",
    health.MoodDateArgs,
    health.mood_clear,
    "Cleared the mood for {date}",
    tier=2,
    intents=("log",),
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
    "expense.update",
    "Change the amount, label or category of an expense already logged.",
    money.ExpenseUpdateArgs,
    money.expense_update,
    "Changed {label} to {amount}",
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
    "Add an event, trip or birthday. A trip is kind trip.",
    events.EventCreateArgs,
    events.event_create,
    "Added {title} on {when}",
    intents=("plan",),
)
_add(
    "event.delete",
    "Remove an event, or cancel a trip. Not for a trip that happened: that is trip.complete.",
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
    "reminder.update",
    "Change an existing reminder's time, day or wording.",
    events.ReminderUpdateArgs,
    events.reminder_update,
    "Moved your reminder: {text} at {at}",
    intents=("plan",),
)
_add(
    "reminder.delete",
    "Cancel a reminder.",
    events.ReminderRefArgs,
    events.reminder_delete,
    "Cancelled the reminder: {text}",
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
    "Write in the day's journal. Adds to that day's text; use mode=replace only when the "
    "user asks to rewrite the entry.",
    notes.JournalWriteArgs,
    notes.journal_write,
    "Journal saved",
    intents=("note",),
    max_per_turn=1,
    version=2,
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
_add(
    "close_day.start",
    "The user wants to close, wrap up or finish their day now. Starts the guided questions.",
    notes.NoArgs,
    notes.close_day_start,
    "Closing your day",
    intents=("plan", "log", "note"),
    sources=frozenset({"llm"}),
    max_per_turn=1,
)
_add(
    "steps.add",
    "Add steps walked today.",
    health.StepsAddArgs,
    health.steps_add,
    "Added {count} steps ({total} today)",
    intents=("log",),
)
_add(
    "sleep.log",
    "Record a night: bed time and wake time, dated the morning.",
    health.SleepLogArgs,
    health.sleep_log,
    "Sleep logged: {hours}",
    intents=("log",),
)
_add(
    "food.add",
    "Count one portion of a food group.",
    health.FoodAddArgs,
    health.food_add,
    "Added a portion of {group}",
    intents=("log",),
)
_add(
    "workout.add",
    "Add an exercise with a number of sets.",
    health.WorkoutAddArgs,
    health.workout_add,
    "Added {sets}×{reps} {exercise}",
    intents=("plan",),
)
_add(
    "workout.set_done",
    "Tick or untick one workout set.",
    health.SetDoneArgs,
    health.workout_set_done,
    "Set of {exercise} {state}",
    intents=("log",),
)
_add(
    "workout.delete",
    "Remove a workout set.",
    health.SetRefArgs,
    health.workout_delete,
    "Removed a set of {exercise}",
    tier=2,
    intents=("log",),
)
_add(
    "meal.plan",
    "Plan a meal; its ingredients go on the grocery list.",
    health.MealPlanArgs,
    health.meal_plan,
    "Planned {title}",
    intents=("plan",),
)
_add(
    "meal.delete",
    "Drop a planned meal and its unbought ingredients.",
    health.MealRefArgs,
    health.meal_delete,
    "Removed meal {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "bill.delete",
    "Remove a bill.",
    money.BillRefArgs,
    money.bill_delete,
    "Removed bill {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "jar.create",
    "Start a savings jar with a target.",
    money.JarCreateArgs,
    money.jar_create,
    "Started jar {name}",
    intents=("plan",),
)
_add(
    "jar.deposit",
    "Put money into a savings jar.",
    money.JarDepositArgs,
    money.jar_deposit,
    "Saved {amount} in {name}",
    intents=("log",),
)
_add(
    "jar.delete",
    "Remove a savings jar.",
    money.JarRefArgs,
    money.jar_delete,
    "Removed jar {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "event.update",
    "Move or rename a calendar event or trip.",
    events.EventUpdateArgs,
    events.event_update,
    "Updated {title} ({when})",
    intents=("plan",),
)
_add(
    "day.plan",
    "Fit the day's open tasks into free time.",
    blocks.DayPlanArgs,
    blocks.day_plan,
    "Planned {count} task(s), {left} left over",
    intents=("plan",),
    max_per_turn=1,
)
_add(
    "goal.create",
    "Start a goal, optionally with a first step.",
    goals.GoalCreateArgs,
    goals.goal_create,
    "Added goal {name}",
    intents=("plan",),
)
_add(
    "goal.update",
    "Change a goal or link a jar or habit to it.",
    goals.GoalUpdateArgs,
    goals.goal_update,
    "Updated goal {name}",
    intents=("plan",),
)
_add(
    "goal.complete",
    "Mark a goal completed: reached, achieved, done. It is kept, with the day it was reached; "
    "a new date moves that day.",
    goals.GoalCompleteArgs,
    goals.goal_complete,
    "Completed goal {name} on {date}",
    intents=("log", "plan"),
)
_add(
    "goal.reopen",
    "Reopen a completed goal, when it was not reached after all.",
    goals.GoalRefArgs,
    goals.goal_reopen,
    "Reopened goal {name}",
    intents=("log", "plan"),
)
_add(
    "goal.delete",
    "Delete a goal for good. Only when the user asks to delete, remove or drop it; never for a "
    "goal that was reached.",
    goals.GoalRefArgs,
    goals.goal_delete,
    "Deleted goal {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "milestone.add",
    "Add a step to a goal.",
    goals.MilestoneAddArgs,
    goals.milestone_add,
    "Added step {title} to {goal}",
    intents=("plan",),
)
_add(
    "milestone.set_done",
    "Mark a goal step done or not done.",
    goals.MilestoneDoneArgs,
    goals.milestone_set_done,
    "Step {title} {state}",
    intents=("log",),
)
_add(
    "milestone.move",
    "Reorder a goal step.",
    goals.MilestoneMoveArgs,
    goals.milestone_move,
    "Moved step {title}",
    sources=_UI,
)
_add(
    "milestone.delete",
    "Remove a goal step.",
    goals.MilestoneRefArgs,
    goals.milestone_delete,
    "Removed step {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "list.add",
    "Add to a list: chores, groceries, packing, gift, booking or homework.",
    lists.ListAddArgs,
    lists.list_add,
    "Added {text} to {list}",
    intents=("plan",),
)
_add(
    "list.set_done",
    "Tick or untick a list item.",
    lists.ItemDoneArgs,
    lists.list_set_done,
    "{text}: {state}",
    intents=("log",),
)
_add(
    "list.delete",
    "Remove a list item.",
    lists.ItemRefArgs,
    lists.list_delete,
    "Removed {text}",
    tier=2,
    intents=("plan",),
)
_add(
    "card.add",
    "Add a flip card for language, study or travel phrases.",
    lists.CardAddArgs,
    lists.card_add,
    "Added card {front}",
    intents=("plan",),
)
_add(
    "card.review",
    "Record whether a flip card was remembered.",
    lists.CardReviewArgs,
    lists.card_review,
    "Reviewed {front}",
    sources=_UI,
)
_add(
    "card.delete",
    "Remove a flip card.",
    lists.CardRefArgs,
    lists.card_delete,
    "Removed card {front}",
    tier=2,
    intents=("plan",),
)
_add(
    "book.add",
    "Add a book to the shelf.",
    reading.BookAddArgs,
    reading.book_add,
    "Added {title}",
    intents=("plan",),
)
_add(
    "book.update",
    "Change a book's status, page, rating or notes.",
    reading.BookUpdateArgs,
    reading.book_update,
    "Updated {title}",
    intents=("log",),
)
_add(
    "book.delete",
    "Remove a book.",
    reading.BookRefArgs,
    reading.book_delete,
    "Removed {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "book.move",
    "Reorder the reading queue.",
    reading.BookMoveArgs,
    reading.book_move,
    "Moved {title} in the queue",
    intents=("plan",),
)
_add(
    "gratitude.delete",
    "Remove a grateful-for line.",
    notes.GratitudeRefArgs,
    notes.gratitude_delete,
    "Removed a grateful-for line",
    tier=2,
    sources=_UI,
)
_add(
    "review.save",
    "Save the weekly review.",
    reviews.ReviewSaveArgs,
    reviews.review_save,
    "Review saved",
    sources=_UI,
    max_per_turn=1,
)
_add(
    "person.add",
    "Add a family member or friend.",
    people.PersonAddArgs,
    people.person_add,
    "Added {name}",
    intents=("plan",),
)
_add(
    "person.update",
    "Change a person's details.",
    people.PersonUpdateArgs,
    people.person_update,
    "Updated {name}",
    intents=("plan",),
)
_add(
    "person.called",
    "Mark that the user spoke with someone today.",
    people.PersonRefArgs,
    people.person_called,
    "Marked {name} called",
    intents=("log",),
)
_add(
    "person.delete",
    "Remove a person.",
    people.PersonRefArgs,
    people.person_delete,
    "Removed {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "chore.add",
    "Add a chore that rotates between people.",
    people.ChoreAddArgs,
    people.chore_add,
    "Added chore {title}",
    intents=("plan",),
)
_add(
    "chore.pass",
    "Count the chore as done and pass the turn on.",
    people.ChoreRefArgs,
    people.chore_pass,
    "Passed on {title}",
    intents=("log",),
)
_add(
    "chore.delete",
    "Remove a chore.",
    people.ChoreRefArgs,
    people.chore_delete,
    "Removed chore {title}",
    tier=2,
    intents=("plan",),
)
_add(
    "plant.add",
    "Add a house plant or plant a garden bed.",
    people.PlantAddArgs,
    people.plant_add,
    "Added {name}",
    intents=("plan",),
)
_add(
    "plant.water",
    "Mark a plant watered today.",
    people.PlantRefArgs,
    people.plant_water,
    "Watered {name}",
    intents=("log",),
)
_add(
    "plant.delete",
    "Remove a plant or clear a bed.",
    people.PlantRefArgs,
    people.plant_delete,
    "Removed {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "yoga.set_flow",
    "Choose the poses of the user's yoga flow.",
    lifestyle.YogaFlowArgs,
    lifestyle.yoga_set_flow,
    "Saved a flow of {count} poses",
    intents=("plan",),
)
_add(
    "practice.log",
    "Log minutes of yoga, breathing, study or a run.",
    lifestyle.PracticeArgs,
    lifestyle.practice_log,
    "Logged {minutes} min of {kind}",
    intents=("log",),
)
_add(
    "athlete.set_goal",
    "Set the race distance and goal time.",
    lifestyle.GoalTimeArgs,
    lifestyle.athlete_set_goal,
    "Goal set: {distance} in {minutes} min",
    intents=("plan",),
)
_add(
    "athlete.move_run",
    "Swap the runs of two weekdays (0 = Monday).",
    lifestyle.MoveRunArgs,
    lifestyle.athlete_move_run,
    "Moved the run",
    intents=("plan",),
)
_add(
    "subject.add",
    "Add a study subject with optional exam and class time.",
    lifestyle.SubjectAddArgs,
    lifestyle.subject_add,
    "Added subject {name}",
    intents=("plan",),
)
_add(
    "subject.delete",
    "Remove a subject.",
    lifestyle.SubjectRefArgs,
    lifestyle.subject_delete,
    "Removed subject {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "stop.add",
    "Add a stop to a trip day.",
    lifestyle.StopAddArgs,
    lifestyle.stop_add,
    "Added {name} to day {day}",
    sources=_UI,
)
_add(
    "stop.update",
    "Change a stop's order, stay or travel mode.",
    lifestyle.StopUpdateArgs,
    lifestyle.stop_update,
    "Updated stop {name}",
    intents=("plan",),
)
_add(
    "stop.delete",
    "Remove a stop.",
    lifestyle.StopRefArgs,
    lifestyle.stop_delete,
    "Removed stop {name}",
    tier=2,
    intents=("plan",),
)
_add(
    "stop.optimize",
    "Reorder a trip day's stops into a shorter route.",
    lifestyle.RouteArgs,
    lifestyle.stop_optimize,
    "Shorter route: saved {km} km",
    intents=("plan",),
)
_add(
    "trip.complete",
    "Mark a trip completed: the user is back, or it happened. It is kept, with the day it ended.",
    events.TripCompleteArgs,
    events.trip_complete,
    "Completed trip {title} on {date}",
    intents=("log", "plan"),
    topic="schedule",
)
_add(
    "trip.reopen",
    "Reopen a completed trip, when it is not over after all.",
    events.TripRefArgs,
    events.trip_reopen,
    "Reopened trip {title}",
    intents=("log", "plan"),
    topic="schedule",
)
_add(
    "trip.set_budget",
    "Set a trip's daily budget.",
    lifestyle.TripBudgetArgs,
    lifestyle.trip_set_budget,
    "Budget set for {title}",
    intents=("plan",),
)
_add(
    "report.send",
    "Send the Zeno team a bug in this app or an idea for it, in the user's own words. Only when "
    "they ask to report or suggest something about Zeno itself.",
    feedback.ReportArgs,
    feedback.report_send,
    "Sent your report to the Zeno team",
    intents=(),
    max_per_turn=1,
    topic="app",
)

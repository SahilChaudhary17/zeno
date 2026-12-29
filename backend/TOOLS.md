# Zeno tool reference

Every change the AI or the app can make is one of these tools. The model only suggests a call;
the backend validates the arguments, applies the business rules, runs it and records how to undo it.
Definitions live in [`app/services/tools/registry.py`](app/services/tools/registry.py), and a test
keeps this table and the registry in step.

Tier 2 marks a removal. `*_ref` arguments are short handles the backend issues for one turn,
so the model never sees database ids.

| Tool | Args | Business rules | Tier | Undo | Summary template |
|---|---|---|---|---|---|
| `block.create` | `title` ≤80, `date`, `start`, `end`, `kind` (`focus`/`habit`/`free`/`event`) | `end > start`, same day, no overlap with existing blocks (`overlap`) | 1 | delete | "Added {title} {start}–{end}" |
| `block.update` | `block_ref`, optional `title`, `date`, `start`, `end` (≥ 1) | only `start` given → keep duration; no overlap | 1 | restore previous | "Moved {title} to {start}–{end}" |
| `block.shift` | `date`, `minutes` 5–180, `from_time` | moves every block starting at/after `from_time`; none → `nothing_to_shift`; no crossing midnight (`past_midnight`) | 1 | restore previous | "Shifted {count} block(s) by {minutes} min" |
| `block.delete` | `block_ref` | none | **2** | restore snapshot | "Removed {title}" |
| `task.create` | `title` ≤120, optional `date` (default today), `top_three` bool, optional `minutes` 5–480, optional `category` (`work`/`money`/`health`/`life`/`home`) | ≤ 3 top-three per date (`top_three_full`) | 1 | delete | "Added task {title}" |
| `task.update` | `task_ref`, optional `title`, `date`, `top_three`, `minutes` (`0` removes it), `category` (`none` removes it) (≥ 1) | something must differ (`no_change`); ≤ 3 top-three per date, done ones included, checked when a task is starred or moves day while starred (`top_three_full`) | 1 | restore previous; refused if its day's top three filled since | "Updated task {title}" |
| `task.complete` | `task_ref` | not already done (`already_done`) | 1 | mark undone | "Completed {title}" |
| `task.uncomplete` | `task_ref` | must be done (`not_done`) | 1 | mark done again | "Reopened {title}" |
| `task.set_top_three` | `task_refs` (1–3), `date` | tasks belong to that date | 1 | restore previous | "Set top three for {date}" |
| `task.delete` | `task_ref` | none | **2** | restore snapshot; refused if its day's top three filled since | "Deleted task {title}" |
| `habit.create` | `name` ≤40, `target_per_week` 1–7 and/or `weekdays` (`mon`…`sun`, unique) | ≤ 12 active habits (`habit_limit`); name unique among active habits, case ignored (`duplicate_name`); `weekdays` set the target, a different `target_per_week` → `weekdays_mismatch`; all seven = any days | 1 | delete | "Started habit {name}" |
| `habit.update` | `habit_ref`, optional `name` ≤40, `target_per_week` 1–7, `weekdays` (`[]` = any days) (≥ 1) | something must differ (`no_change`); name unique (`duplicate_name`); a new target on a habit with weekdays needs matching weekdays (`weekdays_mismatch`), except 7 which clears them; archived → `unknown_ref` | 1 | restore previous | "Updated habit {name}" |
| `habit.archive` | `habit_ref` | archived habits leave the day, the snapshot and the limit; their logs are kept | **2** | unarchive | "Stopped tracking {name}" |
| `habit.log` | `habit_ref`, `date` | once per habit per date (`already_logged`); not after today (`future_date`) | 1 | delete log | "Logged {name}" |
| `habit.unlog` | `habit_ref`, `date` | must be logged (`not_logged`) | 1 | re-insert log | "Unticked {name}" |
| `water.add` | `glasses` ≥1 | none | 1 | subtract | "Logged {glasses} glass(es) of water" |
| `water.remove` | `glasses` ≥1 | not more than today's total (`nothing_to_remove`) | 1 | restore previous | "Removed {glasses} glass(es) of water" |
| `steps.set` | `count` ≥0, `date` | none | 1 | restore previous | "Steps set to {count}" |
| `focus.log` | `minutes` 5–240, `date` | daily total ≤ 960; for focus done without the timer | 1 | delete | "Logged {minutes} min focus" |
| `focus.start` | optional `minutes` 1–240 (default 25) | one timer per user, kept on the server (`prefs` key `focus_timer`); replaces a timer already going; counts toward today | 1 | restore previous | "Focus timer started · {minutes} min" |
| `focus.pause` | none | a running timer (`no_timer`, `no_change`) | 1 | restore previous | "Focus timer paused · {left} min left" |
| `focus.resume` | none | a paused timer (`no_timer`, `no_change`) | 1 | restore previous | "Focus timer resumed · {left} min left" |
| `focus.update` | `minutes` 1–240 (new whole length) or `add_minutes` ±240, one of them | keeps the time already focused; 1–240 in all (`length`); longer than what has gone by (`too_short`) | 1 | restore previous | "Focus timer set to {minutes} min · {left} min left" |
| `focus.stop` | optional `save` (default true) | ends the timer early; with `save`, 5+ minutes focused are logged as a session (daily total ≤ 960) | 1 | restore previous, delete the session | "Focus timer stopped{note}" |

| `book.set_current` | `title` ≤120, `total_pages` ≥1, optional `current_page` | `current_page ≤ total_pages` | 1 | restore previous | "Now reading {title}" |
| `reading.log_pages` | `book_ref`, `pages` ≥1, `date` | not beyond `total_pages` (`past_end`) | 1 | subtract | "Logged {pages} pages of {title}" |
| `expense.add` | `amount_minor` ≥1, `label` ≤60, `category` (`food`/`transport`/`shopping`/`bills`/`health`/`entertainment`/`other`), `date`, optional `currency` | currency must match | 1 | delete | "Logged {amount} · {label}" |
| `expense.update` | `expense_ref`, optional `amount_minor`, `label`, `category` | something must differ (`no_change`) | 1 | restore previous | "Changed {label} to {amount}" |
| `expense.delete` | `expense_ref` | none | **2** | restore snapshot | "Deleted expense {label}" |
| `bill.create` | `name` ≤60, `amount_minor`, `due_date`, optional `repeats_monthly` | marking a repeating bill paid creates next month's | 1 | delete | "Added bill {name} due {due_date}" |
| `bill.mark_paid` | `bill_ref` | not already paid | 1 | mark unpaid | "Marked {name} paid" |
| `event.create` | `title` ≤80, `date`, `kind` (`trip`/`birthday`/`other`), optional `start`, `end`, `category` | `end` needs `start` and must be after it (`bad_range`); `other` with a start and no end lasts 30 minutes | 1 | delete | "Added {title} on {when}" |
| `event.delete` | `event_ref` | none | **2** | restore snapshot | "Removed {title}" |
| `reminder.create` | `text` ≤120, `at` (`date` + `time`) | must be in the future, ≤ now + 30 days | 1 | delete | "I'll remind you: {text} at {at}" |
| `reminder.update` | `reminder_ref`, `text` ≤120?, `date`?, `time`? | new time must be in the future, ≤ now + 30 days | 1 | restore fields | "Moved your reminder: {text} at {at}" |
| `reminder.delete` | `reminder_ref` | owned reminder | 1 | restore | "Cancelled the reminder: {text}" |
| `note.add` | `text` ≤500 | none | 1 | delete | "Saved a note" |
| `mood.set` | `value` (`rough`/`low`/`okay`/`good`), `date` | not after today (`future_date`); a different value than the day has (`no_change`); up to 8 a turn | 1 | restore previous | "Mood noted: {value}" |
| `mood.clear` | `date` | the day must have a mood (`not_set`); not after today (`future_date`) | **2** | restore previous | "Cleared the mood for {date}" |
| `gratitude.add` | `text` ≤200, `date` | ≤ 3 per date (`gratitude_full`) | 1 | delete | "Added to grateful-for" |
| `day.close` | `date` | once per date (`already_closed`); UI only | 1 | delete | "Day closed" |
| `close_day.start` | none | writes nothing; starts the close-the-day questions; model only | 1 | none | "Closing your day" |
| `calendar.sync` | none | model only; run by the companion beside the batch, never by the executor (a sync waits on Google and commits as it goes); same per-minute limit as Sync now; replies in a sentence (synced, up to date, not connected, reconnect) | 1 | none: Google's events are the source | "Synced Google Calendar" |
| `journal.write` | `text` ≤12000, `date`, `mode?` `append` (default) or `replace` | one entry per date, ≤12000 in total; previous text kept for undo | 1 | restore previous | "Journal saved" |
| `steps.add` | `count` | Add steps walked today. | 1 | restore previous | "Added {count} steps ({total} today)" |
| `sleep.log` | `date`, `bed`, `wake` | Record a night: bed time and wake time, dated the morning. | 1 | restore previous | "Sleep logged: {hours}" |
| `food.add` | `group`, `date` | Count one portion of a food group. | 1 | restore previous | "Added a portion of {group}" |
| `workout.add` | `exercise`, `muscle`, `sets`, `reps`, `date` | Add an exercise with a number of sets. | 1 | restore previous | "Added {sets}×{reps} {exercise}" |
| `workout.set_done` | `set_ref`, `done` | Tick or untick one workout set. | 1 | restore previous | "Set of {exercise} {state}" |
| `workout.delete` | `set_ref` | Remove a workout set. | **2** | restore snapshot | "Removed a set of {exercise}" |
| `meal.plan` | `date`, `title`, optional `ingredients` | Plan a meal; its ingredients go on the grocery list. | 1 | restore previous | "Planned {title}" |
| `meal.delete` | `meal_ref` | Drop a planned meal and its unbought ingredients. | **2** | restore snapshot | "Removed meal {title}" |
| `bill.delete` | `bill_ref` | Remove a bill. | **2** | restore snapshot | "Removed bill {name}" |
| `jar.create` | `name`, `target_minor`, optional `monthly_minor` | Start a savings jar with a target. | 1 | restore previous | "Started jar {name}" |
| `jar.deposit` | `jar_ref`, `amount_minor` | Put money into a savings jar. | 1 | restore previous | "Saved {amount} in {name}" |
| `jar.delete` | `jar_ref` | Remove a savings jar. | **2** | restore snapshot | "Removed jar {name}" |
| `event.update` | `event_ref`, optional `title`, optional `date`, optional `start`, optional `end`, optional `category` | Move or rename a calendar event. An event imported from Google stops following Google once changed, unless only its category changed. | 1 | restore previous | "Updated {title} ({when})" |
| `day.plan` | `date` | Fit the day's open tasks into free time. | 1 | restore previous | "Planned {count} task(s), {left} left over" |
| `goal.create` | `name`, optional `why`, optional `target_date`, optional `first_step` | ≤ 12 open goals; completed ones don't count (`goal_limit`) | 1 | restore previous | "Added goal {name}" |
| `goal.update` | `goal_ref`, optional `name`, optional `why`, optional `target_date`, optional `notes`, optional `jar_ref`, optional `habit_ref` | Change a goal or link a jar or habit to it. | 1 | restore previous | "Updated goal {name}" |
| `goal.complete` | `goal_ref`, optional `date` (default today) | not after today (`future_date`); the same day again → `no_change`; a completed goal given a new date moves its day; the goal is kept, at 100%, and leaves the open-goal limit | 1 | restore previous; refused if that would reopen past 12 open goals | "Completed goal {name} on {date}" |
| `goal.reopen` | `goal_ref` | must be completed (`no_change`); ≤ 12 open goals (`goal_limit`) | 1 | restore previous | "Reopened goal {name}" |
| `goal.delete` | `goal_ref` | only when asked to delete; a reached goal is `goal.complete` | **2** | restore snapshot; refused if that would reopen past 12 open goals | "Deleted goal {name}" |
| `milestone.add` | `goal_ref`, `title` | Add a step to a goal. | 1 | restore previous | "Added step {title} to {goal}" |
| `milestone.set_done` | `milestone_ref`, `done` | Mark a goal step done or not done. | 1 | restore previous | "Step {title} {state}" |
| `milestone.move` | `milestone_ref`, `direction` | Reorder a goal step.; UI only | 1 | restore previous | "Moved step {title}" |
| `milestone.delete` | `milestone_ref` | Remove a goal step. | **2** | restore snapshot | "Removed step {title}" |
| `list.add` | `list`, `text`, optional `person_ref`, optional `event_ref`, optional `subject_ref` | Add to a list: chores, groceries, packing, gift, booking or homework. | 1 | restore previous | "Added {text} to {list}" |
| `list.set_done` | `item_ref`, `done` | Tick or untick a list item. | 1 | restore previous | "{text}: {state}" |
| `list.delete` | `item_ref` | Remove a list item. | **2** | restore snapshot | "Removed {text}" |
| `card.add` | `deck`, `front`, `back`, optional `subject_ref` | Add a flip card for language, study or travel phrases. | 1 | restore previous | "Added card {front}" |
| `card.review` | `card_ref`, `knew` | Record whether a flip card was remembered.; UI only | 1 | restore previous | "Reviewed {front}" |
| `card.delete` | `card_ref` | Remove a flip card. | **2** | restore snapshot | "Removed card {front}" |
| `book.add` | `title`, `total_pages`, optional `status` | Add a book to the shelf. | 1 | restore previous | "Added {title}" |
| `book.update` | `book_ref`, optional `status`, optional `current_page`, optional `rating`, optional `notes` | Change a book's status, page, rating or notes. | 1 | restore previous | "Updated {title}" |
| `book.delete` | `book_ref` | Remove a book. | **2** | restore snapshot | "Removed {title}" |
| `book.move` | `book_ref`, `direction` | Reorder the reading queue. | 1 | restore previous | "Moved {title} in the queue" |
| `gratitude.delete` | `gratitude_id` | Remove a grateful-for line.; UI only | **2** | restore snapshot | "Removed a grateful-for line" |
| `review.save` | `week_start`, optional `went_well`, optional `change_next`, optional `highlights` | Save the weekly review.; UI only | 1 | restore previous | "Review saved" |
| `person.add` | `name`, optional `relation`, optional `birthday`, optional `call_every_days` | Add a family member or friend. | 1 | restore previous | "Added {name}" |
| `person.update` | `person_ref`, optional `name`, optional `relation`, optional `birthday`, optional `call_every_days` | Change a person's details. | 1 | restore previous | "Updated {name}" |
| `person.called` | `person_ref` | Mark that the user spoke with someone today. | 1 | restore previous | "Marked {name} called" |
| `person.delete` | `person_ref` | Remove a person. | **2** | restore snapshot | "Removed {name}" |
| `chore.add` | `title`, `person_refs` | Add a chore that rotates between people. | 1 | restore previous | "Added chore {title}" |
| `chore.pass` | `chore_ref` | Count the chore as done and pass the turn on. | 1 | restore previous | "Passed on {title}" |
| `chore.delete` | `chore_ref` | Remove a chore. | **2** | restore snapshot | "Removed chore {title}" |
| `plant.add` | `name`, `every_days`, optional `kind`, optional `bed_no`, optional `harvest_days` | Add a house plant or plant a garden bed. | 1 | restore previous | "Added {name}" |
| `plant.water` | `plant_ref` | Mark a plant watered today. | 1 | restore previous | "Watered {name}" |
| `plant.delete` | `plant_ref` | Remove a plant or clear a bed. | **2** | restore snapshot | "Removed {name}" |
| `yoga.set_flow` | `poses` | Choose the poses of the user's yoga flow. | 1 | restore previous | "Saved a flow of {count} poses" |
| `practice.log` | `kind`, `minutes`, `date` | Log minutes of yoga, breathing, study or a run. | 1 | restore previous | "Logged {minutes} min of {kind}" |
| `athlete.set_goal` | `distance`, `minutes` | Set the race distance and goal time. | 1 | restore previous | "Goal set: {distance} in {minutes} min" |
| `athlete.move_run` | `from_day`, `to_day` | Swap the runs of two weekdays (0 = Monday). | 1 | restore previous | "Moved the run" |
| `subject.add` | `name`, optional `exam_date`, optional `weekday`, optional `class_time` | Add a study subject with optional exam and class time. | 1 | restore previous | "Added subject {name}" |
| `subject.delete` | `subject_ref` | Remove a subject. | **2** | restore snapshot | "Removed subject {name}" |
| `stop.add` | `event_ref`, `day_no`, `name`, optional `stay_minutes`, `x`, `y`, optional `mode` | Add a stop to a trip day.; UI only | 1 | restore previous | "Added {name} to day {day}" |
| `stop.update` | `stop_ref`, optional `stay_minutes`, optional `mode`, optional `direction` | Change a stop's order, stay or travel mode. | 1 | restore previous | "Updated stop {name}" |
| `stop.delete` | `stop_ref` | Remove a stop. | **2** | restore snapshot | "Removed stop {name}" |
| `stop.optimize` | `event_ref`, `day_no` | Reorder a trip day's stops into a shorter route. | 1 | restore previous | "Shorter route: saved {km} km" |
| `trip.complete` | `event_ref`, optional `date` (default today) | a trip only (`not_a_trip`); not after today (`future_date`) nor before the trip's date (`bad_range`); the same day again → `no_change`; the trip leaves the countdown and is listed as completed | 1 | restore previous | "Completed trip {title} on {date}" |
| `trip.reopen` | `event_ref` | a completed trip (`no_change`) | 1 | restore previous | "Reopened trip {title}" |
| `trip.set_budget` | `event_ref`, `amount_minor` | Set a trip's daily budget. | 1 | restore previous | "Budget set for {title}" |

## The focus timer

A timer that runs to its end is finished by the server the next time anything looks at it (the
day, the notification inbox, the companion): the whole length is logged as a focus session
(5+ minutes, within the daily cap) and a `focus` notification is raised for the moment it ended.
The client asks again at that moment, so this happens on time while Zeno is open.

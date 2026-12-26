# Day Planner Pro: behaviour reference

Observed on 2026-12-26 from the public demo (`smartduke.studio/demo/day-planner-pro`), by clicking it in a temporary Chrome profile and reading its browser bundles.

**This is a third-party product.** Use this to understand behaviour. Do not reuse its code, art, icons, UI copy or sample data (`AGENTS.md` §0.9, §4).

## 1. Architecture

- Static Next.js site. **No server logic and no data API**: every rule below runs in the browser, and data lives in `localStorage`.
- Login is a mock (the page says any email and password work).
- Each domain has its own store with a fixed seed. An action saves a snapshot first, so **Undo restores the snapshot**.
- Voice uses the browser's `SpeechRecognition`; spoken words use `speechSynthesis`. The assistant is **regex matching, not an AI model**.
- "Notifications" are six hard-coded toasts on a 16 s timer (first after 4 s).

## 2. Routes

| Route | Page |
|---|---|
| `#today` | Home (also the fallback for unknown hashes) |
| `#calendar` | Month and week calendar |
| `#yoga` / `#athlete` / `#garden` / `#student` / `#travel` | One "lifestyle" slot in the nav; the user picks which of the five |
| `#plans` | Tabs: Goals, Trips, This week, Review |
| `#health`, `#money`, `#family`, `#library`, `#journal`, `#account` | As named |
| `/login/` | Login, sign-up link, Google button (mock) |

**Shell:** desktop left rail or mobile bottom bar; quick add; search; theme toggle; reset demo; avatar with a progress ring = (tasks done + habits ticked today) / (tasks + habits). A right panel has **Assistant** and **Notes** tabs and can be closed. On mobile it opens from a floating button.

**Keyboard:** `N` quick add, `Ctrl/⌘+K` command palette. The palette jumps to any page, and typed text offers "add task".

## 3. Home (`#today`)

| Element | Click behaviour |
|---|---|
| Greeting hero | Time-of-day greeting, count of things still ahead, animated scene |
| Clock pill | Popover: time of day and weather controls ("change the sky") |
| 24 h dial | Shows current block and time left, or free time and the next block |
| "Say or type" bar + mic | Splits the sentence into items (§8.3) |
| Close the day | §7.1 |
| Water card | `+` adds a glass; card opens Health |
| Steps card | Opens Health |
| Reading card | `+10` pages; card opens Library |
| Left today card | Daily budget left, next bill; opens Money |
| Coming up card | Days to next trip and birthday; opens Plans |
| Running late | 15 m / 30 m / 1 h (§8.2) |
| "N to plan" chips | Puts that task in the next free slot |
| Plan my day | Schedules all unplaced tasks (§8.1) |
| Timeline block | Opens editor: title, start, end, fixed or movable, where, notes, checklist, colour, mark done. **Drag** moves it |
| Today's list | Add; done/undone; star into top three or remove; expand subtasks; delete; "see all" dialog |
| Focus timer | 25 or 50 min, pick a task, start/pause/reset, session count and 7-day total |
| Needs attention | Merged list from Money, Family and Plans: late plants, bills due, chores, birthdays, calls. Each row links to its page and has a one-tap action |
| Habits | Tick today (only today is clickable); streak counter |
| Mood | Five levels, each with its own short response |
| Notes panel | Up next, timestamped notes (add/delete), today's rings, tomorrow list |

## 4. Calendar

- Month / week toggle, previous / next, category filters (Work, Me, Family, Health, Money, Trips).
- Day cell opens that day's list. `+` on a day: Event or Task, title, category, time in 15-min steps or all day.
- **Coming up** (next 30 days, including bills and birthdays) and **Needs a date** (undated tasks and next goal steps, each with "pick a day") dialogs.
- Entry to the weekly review.

## 5. Other pages

**Yoga:** 8-pose flow with 2 min per pose (next, jump to pose, start); edit the flow (presets Wake up, Strong, Unwind, or tap poses in order); "Put it on my day"; breathing exercise (in 4, out 6; Calm, Focus, Sleep); 4-week practice history.

**Plans**
- *Goals:* mountain chart with one flag per goal; new goal; goal dialog with next step, days left, pace (days per remaining milestone), add / reorder milestones, monthly progress, linked habits, notes, delete. A goal tied to a savings jar takes its percentage from the jar.
- *Trips:* postcards that flip to a packing checklist.
- *This week:* seven columns; drag chips between days; add a plan.
- *Review:* past reviews and "start review" (§7.2).

**Health:** water (add, undo); workout sets (tick each, 60 s rest timer, muscle map for the week); steps ("log a walk" adds 1,000); sleep dial (drag bed and wake times, 7-night history); food plate (tap a group to add a portion); weekly meal plan (toggling a meal **adds or removes its ingredients in the Family grocery list**); grocery checklist.

**Money:** month donut by category against budget; quick expense (amount, label, category chip), delete; bills calendar with "mark as paid"; savings jars (`+25`, `+100`, contribute the monthly amount); six-month chart.

**Family:** member cards; chore rota ("Pass" moves the turn and counts a job); birthdays with countdown and gift checklist; shared Chores and Groceries lists (assignee, add, done, delete); "keep in touch" (days since last call, mark called); plants (days since watering, water); job leaderboard; spin-the-wheel.

**Library:** current book (page slider, `+10`, finish); yearly goal; 14-day pages chart; flip cards for language practice (Again +2 xp, Got it +10 xp); shelf with All / Read / Reading / Want filters; book dialog (status, progress, notes); reorderable "next up" queue; 12-week heatmap.

**Journal:** three gratitude lines per day with previous/next day; 30-day mood line; entries with write, search and #tags; year grid coloured by mood; focus garden (one flower per focus session).

**Account:** photo, name, email; planning hours (default 08:00–21:00); theme; change password; **download backup** (JSON: `app`, `saved`, `data`), restore from file; delete account (confirm); log out.

**Athlete:** pick race (5K, 10K, half, marathon); slider sets goal time, giving per-km pace and split times; weekly run plan (drag runs between days); today's run.

**Garden:** eight beds; crop dialog (growth %, water, pick, clear, planting date); plant into an empty bed; today's jobs (put on my day); harvest order; planting calendar by month. A bed is thirsty when days since watering ≥ the crop's interval.

**Student:** subjects with exam countdown and readiness %; flashcards ("Not yet" / "I knew it" change the topic level); 7-day study plan; study timer (15/25/45); homework add / done; weekly timetable; grades calculator = exam mark needed from mark so far, exam weight and target.

**Traveller:** multiple trips; per-day stop list with add, remove, reorder and stay length; walk / transit / taxi; route map; "save X km" reorder; bookings; packing; trip budget per day; phrasebook with audio. Distance = straight line × 1.25; travel time = distance × per-km minutes + mode wait.

## 6. Data model (client stores)

| Store | Contents |
|---|---|
| day | blocks {title, start, end (minutes), tone, where, notes, steps, tasks[], locked, done}, tasks {title, done, top, tag, mins, steps}, habits {name, icon, goal, week[7], streak}, notes, mood, focus {done, goal, length} |
| calendar | events {title, date, start?, end?, kind, task?, weekly?} |
| health | water {glasses, goal, last}, workout, steps {today, goal, week}, sleep {bed, wake, nights}, plate, meals {day, items, on}, bought |
| money | dailyBudget, monthBudget, spends {label, amount, cat, time}, bills {name, amount, day-of-month, kind, paidMonth}, jars {goal, saved, monthly}, months |
| plans | goals {name, why, milestones[], jar?}, trips, week plans |
| family | people, rota {order, turn}, birthdays, wheel, friends {last, every}, plants {since, every}, chores, groceries, week job counts |
| library | books {pages, page, status, rating, notes}, queue, currentId, goal, pagesLog, heat |
| journal, review, study, trips, life, settings | gratitude and entries; past reviews; subjects and homework; itineraries; lifestyle pick and its data; planning hours |

## 7. Multi-step flows

**7.1 Close the day:** short "winding down" step, then a night-themed postcard: tasks ticked, habits, focus sessions, blocks done, water, steps, pages read, spent, grateful x/3. One button closes it.

**7.2 Weekly review (5 steps):** (1) numbers: tasks, focus hours, habits %, average steps, average sleep, spend, against last week; (2) per-habit week grid; (3) mood strip, pick highlights from gratitude lines, "what went well", "what will you change"; (4) each goal: done it / next week; (5) next week. The saved review shows in Plans.

## 8. Logic

### 8.1 Plan my day
1. Take open tasks that are not already in a block.
2. If two or more take ≤ 15 min, merge them into one "quick jobs" block.
3. Order: top three first, then longest first. Block length = estimate rounded up to 15, minimum 30 (default 30).
4. Place each in the first free gap within planning hours, not before now, avoiding blocks and today's timed calendar events.
5. Report how many were placed. Leftovers get a "move to tomorrow" action. Undo is offered.

### 8.2 Moving things (running late, drag, spoken add)
- Fixed, done and already-started blocks stay. Later movable blocks are pushed past any overlap, in start order.
- A block that would end after 23:00 goes to tomorrow's calendar.
- Running late: the current block grows, but not past the next fixed one. With no current block, a busy gap of N minutes from now pushes what follows. No number given = 15 min; maximum 240.

### 8.3 Text capture
One sentence is checked in this order; the first match wins:

| Type | Trigger | Result |
|---|---|---|
| Mood | starts "feeling / I feel / mood" + mood word | today's mood |
| Expense | currency symbol or word, or "spent/paid N" | spend; category by keyword, default shopping |
| Reading | "read N pages" | advances current book |
| Water | "N glasses/cups of water", "drank water" | water count (capped at goal + 6) |
| Goal | "goal…", "I want to", "save for", "learn to", "by next year" | new goal with a first step |
| Habit | "habit:", "every day", "daily" | new habit |
| Note | "note / idea / remember that:" | timestamped note |
| Event | has a time or "every <weekday>" | today's timeline if today, else calendar |
| Task | anything else | future date → calendar task; otherwise today's list |

- Dates: today, tonight, tomorrow, weekday names ("by", "next", "this"), "on the 14th", "every Monday".
- Times: "at 6", "6:30pm", "2–3". A bare 1–6 means pm. A time already past today becomes pm or tomorrow.
- Category (health, trip, family, work, money, me) comes from keywords and family members' names.
- **Say-it (many items):** split on commas, semicolons, "then", or "and" before a verb; understands "for 30 min", "after/before <existing item>" and spoken numbers. It previews the items and asks before adding.
- Quick add has a type chip (Auto, Task, Event, Habit, Expense, Note, Health, Reading, Goal, Mood) that overrides detection.

### 8.4 Assistant commands, in match order
help → plan my day → running late → move/shift X to T (or tomorrow) → done/finished/tick X → remove/cancel X → open <page> → "I have N minutes" (suggests a fitting task) → questions (study, trip, money, free time, tomorrow, this week, what first, what's next, progress, today) → otherwise treat as capture and ask to confirm.

- Items are matched by shared words; no match gives "can't find it".
- Plan, late, move, done and remove act at once with Undo. Captures ask first.

### 8.5 Derived values
- Habits tick themselves: Water (goal met), Read (≥ 20 pages today), Move (all workout sets or step goal), Journal (entry or gratitude today).
- Blocks and their tasks share done state both ways.
- Left today = daily budget − sum of spends.
- Bill next due = its day this month or next; paid if `paidMonth` matches that month.
- Goal % = jar saved/target if linked, else milestones done/total.
- Day phase: night before 05:30 or from 20:30; dawn before 08:00; dusk from 17:30; else day.

## 9. Weaknesses to avoid copying
- No date rollover: spends, water and ticks are not stored per day, and habit weeks are arrays by weekday.
- Streaks are a counter that toggling changes, not computed from history.
- Much history (charts, heatmaps, last week's figures) is seed data.

## 10. Against Zeno today

| Area | Zeno scope |
|---|---|
| Home cards, list, timeline, habits, focus, mood, close the day | In MVP; writes go through the tool executor |
| Text/voice capture and assistant | F1–F3: Sarvam suggests tools and the backend executes (Golden Rule), replacing the regex router |
| Plan my day, running late reflow | `block.shift` exists; the free-slot planner is a backend rule worth designing from §8.1–8.2 |
| Calendar, Goals, Health, Wallet, People, Reading, Journal, Review | "Coming soon" stubs in the MVP (§4) |
| Lifestyle pages, chore rota, plants, wheel, meal plan, phrase cards, shared family lists | Not in the spec; adding them is a scope decision |

## 11. Not verified
- Real microphone input, photo upload, backup restore, Google button, sign-up page.
- Drag was checked on the timeline only; other drag and reorder interactions are read from on-screen hints.
- Some controls inside secondary dialogs were listed but not each clicked.
- Scoring formulas for study readiness, athlete plan and trip reordering were not traced.

# Migrations not yet applied to the deployed database

Applied to the local database only. They go to the deployed (Neon) database together, in order,
with `alembic upgrade head` run against `DATABASE_URL_UNPOOLED`. Deploy the code with them: the
app reads these columns, so new code on an old schema fails ("Couldn't load your day").
Clear this list once they are live.

| Revision | What it changes | Safe on existing data | Local |
|---|---|---|---|
| `0002_habit_weekdays` | `habits.weekdays_mask` integer, nullable | yes: null = any days, as before | applied 2026-12-29 |
| `0003_goal_trip_completion` | `goals.completed_on` and `events.completed_on` dates, nullable | yes: null = not completed, as before | applied 2026-12-29 |

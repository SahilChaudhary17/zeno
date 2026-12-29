# Migrations not yet applied to the deployed database

Applied to the local database only. They go to the deployed (Neon) database together, in order,
with `alembic upgrade head` run against `DATABASE_URL_UNPOOLED`. Deploy the code with them: the
app reads these columns, so new code on an old schema fails ("Couldn't load your day").
Clear this list once they are live.

| Revision | What it changes | Safe on existing data | Local |
|---|---|---|---|
| `0002_habit_weekdays` | `habits.weekdays_mask` integer, nullable | yes: null = any days, as before | applied 2026-12-29 |
| `0003_goal_trip_completion` | `goals.completed_on` and `events.completed_on` dates, nullable | yes: null = not completed, as before | applied 2026-12-29 |
| `0004_google_sign_in` | `users.password_hash` nullable; new `user_identities` and `oauth_flows` tables | yes: existing accounts keep their passwords; downgrade is unsafe once a Google-only account exists | applied 2026-12-29 |
| `0005_google_calendar` | new `google_connections` (with `auto_categorise`, default on) and `google_calendars` tables; `events.source` (default `zeno`), `google_calendar_id`, `external_id`, `google_date`, `edited_at` | yes: existing events become `source = zeno`, nothing else changes | applied 2026-12-29 |

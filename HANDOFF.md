# HANDOFF
Last updated: 2026-12-28 00:45 IST · Tool: Claude Code · Branch: feature/brain-dump · Last commit: d5d5f62 feat: increase text limits for journal entries and various inputs

## Now
- Active feature: hosting on Vercel + Neon (submission Dec 30)
- Goal of current step: owner creates the Neon branches and Vercel project, then deploy
- State: code done and uncommitted. Not deployed, never run against Neon or its pooler. The local app won't start until `.env` has the Neon dev strings.

## Done this session
- [x] MySQL to Postgres (asyncpg, one fresh migration 0001, same schema as before); `vercel.json`; cron purge; global daily limits; busy message
- [x] Fixed a 500 on parallel requests from one user (`services/streaks/service.py`)
- [x] 130 backend tests ran on a local Postgres 17 before the last fixes (2 failed, fixed); 127 affected ones passed after. Built app checked in Chrome under the deploy headers with mock Sarvam

## Next steps (in order)
1. Owner: Neon project in US East with `dev` and `staging` branches; paste dev strings into `.env`.
2. `alembic upgrade head` on each branch (README, Deploy).
3. Owner commits, then give the Vercel steps in chat; Vercel project with the Services preset and env vars.
4. On the live site: `/api/v1/health` shows mock false; signup, a voice message, Safari recording size (4.5 MB cap).
5. Then F4 wake phrase, only after the owner approves it.

## Blockers / questions for the human
- Neon and Vercel accounts and strings.
- Copy the old local MySQL `zeno` data into Neon dev? Not done.
- Contact address and operator name for the legal pages; legal review.
- Still open from the design audit: "I'll remind you" while reminders never fire; `SARVAM_MOCK` defaults on; retries can log twice; unsupported languages are still acted on.

## Gotchas learned
- Voice length is decoded server-side (`services/audio/duration.py`, PyAV). `python -m uv` works; `uv sync` needs `--inexact --no-install-project` while the dev server runs.
- `uv` is not on PATH here: use `backend/.venv/Scripts/{pytest,ruff,mypy,alembic}.exe`.
- Left from the review, not fixed: handler exceptions are swallowed unlogged (`executor.py`); a concurrent duplicate `request_id` can 500; dialog strings are hardcoded English.

## Session log (last 10)
- 2026-12-28 · Claude Code · Ported to Postgres, added Vercel setup and public-launch limits
- 2026-12-27 · Claude Code · Reviewed the branch and fixed the ten findings
- 2026-12-27 · Claude Code · Original animated scenery on every page and sign-in
- 2026-12-27 · Claude Code · Built sessions and F1 gaps on the mock; new palettes and sidebar
- 2026-12-27 · Claude Code · Design system, single-request chat call, F1 gap review
- 2026-12-26 · Claude Code · Built every planner page, Settings and Lifestyle with tools, migration 0004
- 2026-12-26 · Claude Code · Built the voice/text companion; scope widened to the full planner
- 2026-12-26 · Claude Code · Mapped the Day Planner Pro demo into docs/day-planner-pro-reference.md
- 2026-12-26 · Antigravity · Built tool executor (30 tools), migration 0003, streaks/score, and wired all Home UI writes with Undo
- 2026-12-25 · Claude Code · Onboarding, headers, day data, seed and Home UI (F0)

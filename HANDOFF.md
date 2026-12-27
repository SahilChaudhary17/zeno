# HANDOFF
Last updated: 2026-12-27 14:00 IST · Tool: Claude Code · Branch: feature/brain-dump · Last commit: a7246a2 feat: add new components and hooks

## Now
- Active feature: F1 brain dump
- Goal of current step: close the F1 gaps below
- State: working on the mock (`SARVAM_MOCK=1`; the owner switches back to the key later). Uncommitted: companion layer, planner pages, tool calling, design system.

## Done this session
- [x] Design system "dawn to dusk" (`frontend/src/index.css`, §4.1) and guard test
- [x] One chat call for a short single request (`services/sarvam/client.py` `is_one_request`)
- [x] Chrome check: ten pages in both themes, sign-in, one typed mock command with Undo

## Next steps (in order)
1. Owner approves `docs/plan-sessions-and-brain-dump.md` (sessions, then the F1 gaps). Don't build before that.
2. After approval: commit the current work (ask first), then follow the plan's order.

## Blockers / questions for the human
- Approval of the plan and its "Choices for the owner".

## Gotchas learned
- `.env` changes need a backend restart (or any code edit under `--reload`); check `mock` at `/api/v1/health`.
- Run `npm run test` from a path with an uppercase drive letter (`A:\...`); lowercase `a:` fails with "Invalid Chai property".
- Don't rewrite source files through tools that may read UTF-8 as cp1252: it corrupted `strings.ts` once (’ and · became mojibake). DOM checks don't catch it; look at screenshots.
- UI checks: `.ui-tests/cdp.mjs` reuses an open Chrome. The owner wants it left open. Start it from PowerShell; a Chrome started from Git Bash dies with the command. Test account `ui-check@example.com` exists in local MySQL.
- `alembic check` reports an old FLOAT/Double drift on `companion_turns.confidence` (migration 0003).
- `backend/app/services/tools/handlers/*.py` use `date as Date` / `time as Time` aliases inside Pydantic models with a field named `date` or `time`.
- Reminder `time` strings must be zero-padded (`"09:00"`).
- Use `python -m uv` on this machine if `uv` isn't on PATH.

## Session log (last 10)
- 2026-12-27 · Claude Code · Design system, single-request chat call, F1 gap review
- 2026-12-26 · Claude Code · Built every planner page, Settings and Lifestyle with tools, migration 0004
- 2026-12-26 · Claude Code · Built the voice/text companion; scope widened to the full planner
- 2026-12-26 · Claude Code · Mapped the Day Planner Pro demo into docs/day-planner-pro-reference.md
- 2026-12-26 · Antigravity · Built tool executor (30 tools), migration 0003, streaks/score, and wired all Home UI writes with Undo
- 2026-12-25 · Claude Code · Onboarding, headers, day data, seed and Home UI (F0)
- 2026-12-25 · VS Code · Added the Chrome/CDP UI testing rule (AGENTS.md §20)
- 2026-12-25 · Cursor · Split spec into Cursor rules and audited implementation
- 2026-12-25 · VS Code · Login and signup UI and auth API on feature/login
- 2026-12-25 · Cursor · Fixed settings so backend loads repo-root `.env`

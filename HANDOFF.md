# HANDOFF
Last updated: 2026-12-27 16:40 IST · Tool: Claude Code · Branch: feature/brain-dump · Last commit: 57f32be feat: companion, planner pages, tool calling, design system

## Now
- Active feature: F1 brain dump + companion sessions
- Goal of current step: the owner tries it, then the live check with the real key (B7)
- State: built and checked on the mock. `.env` is `SARVAM_MOCK=0` (real key; a triage and a one-tool chat call passed, speech to text not yet tried). Uncommitted since `57f32be`. Local MySQL is at migration 0005.

## Done this session
- [x] Sessions, compact history, "undo that" (`services/companion/{sessions,history}.py`)
- [x] Long speech in clips, 4000-char text, 20 actions, voice quota and `sarvam_usage`
- [x] Chat thread, undo toast, hold-to-talk; new palettes, glass cards, non-scrolling sidebar
- [x] Animated page banners, time of day and weather (`shared/components/scenery/`, `shared/lib/sky.ts`)

## Next steps (in order)
1. Owner tries the mic, the colours and the banners; commit when asked.
2. B7: real key and mic, three brain dumps and a follow-up; tune `companion_system.md`. Then try Dictate (`TODO(verify)` model ID and price).
3. Spec leftovers: `companion-context.tsx` states, `sarvam_pricing` and cost (F7), spoken replies.

## Blockers / questions for the human
- None.

## Gotchas learned
- Recharts bars stay at zero height while the Chrome window is hidden: call `Page.bringToFront` before chart screenshots.
- `.env` changes need a backend restart (or any code edit under `--reload`); check `mock` at `/api/v1/health`.
- Run `npm run test` from a path with an uppercase drive letter (`A:\...`); lowercase `a:` fails with "Invalid Chai property".
- Don't rewrite source files through tools that may read UTF-8 as cp1252: it corrupted `strings.ts` once (’ and · became mojibake). DOM checks don't catch it; look at screenshots.
- UI checks: `.ui-tests/cdp.mjs` reuses an open Chrome. The owner wants it left open. Start it from PowerShell; a Chrome started from Git Bash dies with the command. Test account `ui-check@example.com` exists in local MySQL.
- `alembic check` reports an old FLOAT/Double drift on `companion_turns.confidence` (migration 0003).
- `backend/app/services/tools/handlers/*.py` use `date as Date` / `time as Time` aliases inside Pydantic models with a field named `date` or `time`.
- Reminder `time` strings must be zero-padded (`"09:00"`).
- Use `python -m uv` on this machine if `uv` isn't on PATH.

## Session log (last 10)
- 2026-12-27 · Claude Code · Original animated scenery on every page and sign-in
- 2026-12-27 · Claude Code · Built sessions and F1 gaps on the mock; new palettes and sidebar
- 2026-12-27 · Claude Code · Design system, single-request chat call, F1 gap review
- 2026-12-26 · Claude Code · Built every planner page, Settings and Lifestyle with tools, migration 0004
- 2026-12-26 · Claude Code · Built the voice/text companion; scope widened to the full planner
- 2026-12-26 · Claude Code · Mapped the Day Planner Pro demo into docs/day-planner-pro-reference.md
- 2026-12-26 · Antigravity · Built tool executor (30 tools), migration 0003, streaks/score, and wired all Home UI writes with Undo
- 2026-12-25 · Claude Code · Onboarding, headers, day data, seed and Home UI (F0)
- 2026-12-25 · VS Code · Added the Chrome/CDP UI testing rule (AGENTS.md §20)
- 2026-12-25 · Cursor · Split spec into Cursor rules and audited implementation

# HANDOFF
Last updated: 2026-12-27 22:30 IST · Tool: Claude Code · Branch: feature/brain-dump · Last commit: 3ca34cf feat(ui): implement original UI design and voice wake word functionality

## Now
- Active feature: F1–F3 companion, live check
- Goal of current step: owner tests with `docs/companion-test-prompts.md`
- State: brain-dump fixes uncommitted on top of `3ca34cf`; 63 companion and tool tests pass. The local `.env` has `SARVAM_MOCK=1`: set 0 and restart for real speech.

## Done this session
- [x] Mic only on tap or hold; `/companion/transcribe` then `/companion/text`; 30-minute meeting default (`companion-6`); 55 companion and tool tests pass
- [x] Companion chat rebuilt with shadcn message-scroller, message, bubble, item, marker (`companion-chat.tsx`); `.cursor/` no longer ignored
- [x] `water.remove`, correction rules (`companion-4`), smaller tool schemas; 51 companion and tool tests pass
- [x] Sessions, compact history, "undo that" (`services/companion/{sessions,history}.py`)
- [x] Long speech in clips, 4000-char text, 20 actions, voice quota and `sarvam_usage`
- [x] Chat thread, undo toast, hold-to-talk; new palettes, glass cards, non-scrolling sidebar
- [x] Animated page banners (`shared/components/scenery/`) with live weather (`services/weather/`, `hooks/use-sky.ts`)
- [x] One companion button with auto-listen; thin reserved scrollbars
- [x] Profile page and nickname (migration 0006); Day notes moved into the companion panel
- [x] Account soft delete (migration 0007); full-height companion panel; tests now run only for affected files

## Next steps (in order)
1. Owner runs `docs/companion-test-prompts.md`; commit when asked.
2. F1–F3 done; the model can still skip an item and report all done. Wake word: the owner builds it on a new branch (on-device, panel open; Chrome 159 offers on-device en-US, en-IN, hi-IN).
3. Tool gating: Prism can miss the second intent of a two-part request.
4. Spec leftovers: `companion-context.tsx` states, `sarvam_pricing` and cost (F7), spoken replies.

## Blockers / questions for the human
- Privacy page is still a placeholder: it must mention location and Open-Meteo before launch.

## Gotchas learned
- 105B returned 0 reasoning tokens at `low` and `medium`; small prompt wording changes flip its behaviour, so replay live cases before changing `companion_system.md`.
- Prism scores vary between runs on the same text.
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

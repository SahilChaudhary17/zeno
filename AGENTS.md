# AGENTS.md: Zeno

> **Source of truth** for this project. Every AI coding agent (Cursor, Google Antigravity, VS Code agents, Claude, Codex) and every human reads this file **before** making changes.
> If code and this file disagree, this file wins, or this file is updated in the same change.
> If your tool doesn't load `AGENTS.md` automatically, point it at this file. Keep one source; don't maintain diverging copies.
> Pitch material lives in `PITCH.md`. Keep it consistent with this file.

---

## ⭐ GOLDEN RULE (overrides everything else)

> **The LLM never acts. It only *suggests* tool calls chosen from a fixed list of tools that are predefined in the backend. The backend alone decides whether a suggested call is valid and allowed, executes it, and reports what actually happened.**
>
> - Tools exist **only** in `services/tools/registry.py` (§8.3.4). No other code path writes user data on behalf of the model.
> - Anything the user is told was done comes from **backend execution results**, never from model text. The model cannot claim an action.
> - Unknown tool, invalid arguments, foreign IDs or broken business rules → the call is **rejected and reported**, never "fixed up" or guessed.
> - UI buttons use the **same tool executor** (`source = "ui"`). There is one write path for the whole product.

---

## 0. Agent rules (always)

1. **Read this file before your first edit in a session**, then read `HANDOFF.md` (§19). Re-read the section you're working in before touching it.
   **Keep `HANDOFF.md` and `CHANGELOG.md` current** (§19). Update `HANDOFF.md` at every milestone and **always before ending a session or when the human says they're switching tools**. No session ends with progress that exists only in chat history.
2. **Never invent APIs.** Don't guess Sarvam endpoint paths, parameters, model IDs or SDK methods, or library APIs you haven't verified. Use §10 or the official docs:
   - https://docs.sarvam.ai · index: https://docs.sarvam.ai/llms.txt · docs MCP server: `https://docs.sarvam.ai/_mcp/server`
   If you can't confirm something, write `TODO(verify): <what>` and stop. Don't guess.
3. **Follow the Golden Rule.** To add a capability, add a tool to the registry *and* to the table in §8.3.4 in the same change. Never let model output reach the DB, a template or the user without passing through the executor (§8.3.3).
4. **Secrets live only in the backend** (`backend`). The frontend never calls Sarvam and never sees keys.
5. **Admins never see user content.** Enforced in the database, not just the UI (§9). Never add an admin query that touches content tables.
6. **Telemetry never contains content** (§12). Only events and properties from the allow-list. No free text, no amounts, no transcripts, no titles, no IPs.
7. **Schema changes only through Alembic migrations.** DBeaver is for *viewing* data; never alter tables by hand.
8. **Minimal dependencies.** Use what's in §5. Adding a package requires a row in §5.3 with the reason. Prefer platform APIs (Web Audio, MediaRecorder, EventSource, `fetch`, `sendBeacon`, Python stdlib).
9. **Original UI only.** Don't copy code, illustrations, icons, copy text or assets from any third-party product, including the planner that inspired this design (§4).
10. **Small, scoped changes.** One feature or fix per change. No drive-by refactors or renames.
11. **Definition of done:**
    - `frontend`: `npm run lint && npm run typecheck` pass
    - `backend`: `uv run ruff check . && uv run ruff format --check . && uv run mypy app` pass
    - **Tests only when the change needs them, and only the affected files** (`uv run pytest tests/test_x.py`, `npm run test -- <file>`). Never run a whole suite unless the human asks. Docs, copy and styling changes need none.
    - Works with `SARVAM_MOCK=1` **and** a real key
    - New telemetry events added to §12.3; §15 Status updated; decisions appended to §16
    - `CHANGELOG.md` → `[Unreleased]` entry added; `HANDOFF.md` updated
12. **Commit daily** using Conventional Commits (`feat(web): …`, `fix(api): …`, `docs: …`).
13. **When product behaviour is unclear**, follow §2, §3 and §7 literally. If it's not covered, ask the human.
14. **Any UI testing uses Chrome driven by CDP scripts** (§20). Read §20 before the first browser check.

---

## Rule index (read the matching file before working in that area)

The spec is split by topic into `.cursor/rules/`. Those files and this one together are the source of truth; `§` numbers are unchanged. Cursor attaches them by file path or description. **Other tools must open them by hand from this table.** Edit a rule in its one place; don't copy it back here.

| Sections | File | Covers |
|---|---|---|
| §1, §2, §18 | [`product-scope.mdc`](.cursor/rules/product-scope.mdc) | Product definition, demo moment, MVP vs v1 scope, open decisions |
| §3 | [`global-requirements.mdc`](.cursor/rules/global-requirements.mdc) | Launch requirements G1-G17: accounts, locale, quotas, security, privacy, accessibility |
| §4 | [`ui-design.mdc`](.cursor/rules/ui-design.mdc) | Original UI design: navigation, hero, dial, cards, postcard |
| §5, §15 | [`tech-stack.mdc`](.cursor/rules/tech-stack.mdc) | Fixed tech stack, dependency log, commands and env vars |
| §6 | [`voice-wake-word.mdc`](.cursor/rules/voice-wake-word.mdc) | Companion states and the Hey Zeno wake word |
| §7 | [`features.mdc`](.cursor/rules/features.mdc) | Feature IDs F0-F16, onboarding, streak and day score |
| §8.1, §8.2 | [`backend-architecture.mdc`](.cursor/rules/backend-architecture.mdc) | Repo layout and backend package rules |
| §8.3 | [`tool-calling.mdc`](.cursor/rules/tool-calling.mdc) | Golden Rule implementation: tool registry, executor pipeline, undo, required tests |
| §8.4, §9 | [`data-and-admin.mdc`](.cursor/rules/data-and-admin.mdc) | Data model and admin privacy by construction |
| §10 | [`sarvam.mdc`](.cursor/rules/sarvam.mdc) | Verified Sarvam API facts and integration rules |
| §11 | [`notifications.mdc`](.cursor/rules/notifications.mdc) | SSE notifications, producers, worker |
| §12 | [`telemetry.mdc`](.cursor/rules/telemetry.mdc) | Privacy-safe telemetry and the event allow-list |
| §13 | [`api-contract.mdc`](.cursor/rules/api-contract.mdc) | API routes and shared response shapes |
| §14 | [`frontend.mdc`](.cursor/rules/frontend.mdc) | Frontend structure, naming, types, shared pieces, PWA |
| §16 | [`decisions-log.mdc`](.cursor/rules/decisions-log.mdc) | Append-only decisions log: why X was chosen |
| §17 | [`hackathon-plan.mdc`](.cursor/rules/hackathon-plan.mdc) | Day-by-day plan and submission checklist |

---

## 15. Status

**Status** (update with every change; states `todo` → `in-progress` → `done` / `cut`):

| ID | State | Notes |
|---|---|---|
| F0 | done | Auth, onboarding, Home (read-only until F2), seed, API security headers. Static host must send the headers too once chosen (D3) |
| F1 | in-progress | Brain dump works with the real key (long speech as Saaras clips; Dictate not used). Not reliable yet: in live runs an item is sometimes missed |
| F2 | done | Voice logging, follow-up corrections and undo, checked live with the real key |
| F3 | done | Prism intent and topic triage with a confidence threshold, checked live |
| F4–F7, F9 | todo | MVP |
| F8 | done | Streaks and day score (with the executor) |
| Planner pages | done | All pages built with tools and read models; checked with the offline mock only |
| F10 | in-progress | Settings, password change, export and delete account done; restore from a backup not built |
| F11–F12 | todo | MVP stretch |
| F13–F16 | todo | v1 |

---

## 19. Session continuity: HANDOFF.md and CHANGELOG.md

The human switches between coding assistants (Cursor, Antigravity, VS Code, others). Chat history doesn't carry over, so **the repo is the memory**. Four files, four jobs; don't mix them:

| File | Answers | Lifespan |
|---|---|---|
| `AGENTS.md` §15 Status | Which features are todo / in progress / done? | Permanent |
| `AGENTS.md` §16 Decisions | Why did we choose X? | Permanent, append only |
| `HANDOFF.md` | What is in flight right now, and what's next? | Living scratchpad, overwritten |
| `CHANGELOG.md` | What changed, in which version? | Permanent, append only |

### 19.1 HANDOFF.md rules
- **Start of session:** read `AGENTS.md`, then `HANDOFF.md`, then run `git log --oneline -10` and `git status`. If `HANDOFF.md` disagrees with the code or git, trust git and fix `HANDOFF.md` first.
- **Update it** when a step in the active task finishes, when you hit a blocker, and **always** before the session ends or the human switches tools. If the human says "handoff", "switching" or "wrap up", update it immediately and reply with its "Next steps" section.
- **Keep it short** (≤ 150 lines). Overwrite the *Now* sections; keep only the last 10 entries in *Session log* (git history has the rest).
- **Promote, don't hoard:** a lasting decision moves to §16; a verified Sarvam fact (endpoint, parameter, format) moves to §10 and its `TODO(verify)` is removed; a finished feature updates §15. Then delete it from `HANDOFF.md`.
- **Never** put secrets, API keys, user data or full model transcripts in it.
- Commit it with the work it describes (`docs(handoff): …` when it's the only change).

Fixed format (keep these headings, in this order):
```markdown
# HANDOFF
Last updated: <YYYY-MM-DD HH:MM IST> · Tool: <Cursor | Antigravity | VS Code | other> · Branch: <name> · Last commit: <short sha + subject>

## Now
- Active feature: <F-id + name>
- Goal of current step: <one sentence>
- State: <working | broken (why) | half-done (what's missing)>

## Done this session
- [x] <item> (<files>)

## Next steps (in order)
1. <concrete action with file paths>

## Blockers / questions for the human
- <none, or the question>

## Gotchas learned
- <non-obvious fact the next agent must know; promote when permanent>

## Session log (last 10)
- <date> · <tool> · <one-line summary>
```

### 19.2 CHANGELOG.md rules
- Format: [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/) + [Semantic Versioning](https://semver.org/).
- All new entries go under `## [Unreleased]`, grouped by `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`.
- One line per change, written for a reader of the product, ending with the feature ID and area: `- Voice logging updates several cards from one sentence, with undo (F2, web+api)`.
- Add an entry in the **same commit** as any user-visible change, API contract change (§13), tool registry change (§8.3.4), DB migration or security fix. Pure refactors and test-only changes don't need one.
- **Releases:** the hackathon submission on Dec 30 becomes `0.1.0`. To release: rename `[Unreleased]` to `[x.y.z] - YYYY-MM-DD`, add a fresh empty `[Unreleased]` above it, tag the commit `vx.y.z`. Before `1.0.0`, breaking changes bump the minor version.

---

## 20. UI testing: Chrome over CDP

Applies **whenever UI-based testing is needed**: checking a page, flow, layout, theme or responsive change in a real browser, reproducing a UI bug, or taking screenshots. Vitest tests (§0.11) still apply; this is in addition to them.

- **Browser:** Google Chrome (not Edge), driven over the **Chrome DevTools Protocol** by scripts you write. Start it with `--headless=new --remote-debugging-port=0 --user-data-dir=<fresh temp dir>` and read the port from `DevToolsActivePort` in that dir. Run headed only if the human wants to watch.
  Windows path: `C:\Program Files\Google\Chrome\Application\chrome.exe`.
- **No new packages:** use Node's built-in `WebSocket` and `fetch` (Node 22+). Don't add Puppeteer, Playwright or Selenium.
- **Scripts are throwaway.** Put scripts, screenshots and logs **only** in `.ui-tests/` at the repo root (gitignored). Delete what you created there when the check is done, unless the human asks to keep it. Never commit them or put them in `frontend/` or `backend/`.
- **Clean up:** close only the Chrome and dev servers you started, and remove the temp profile. Never attach to the human's own Chrome profile.
- **Test data only:** use made-up accounts and values, never real user data or keys.
- **Report** what you actually checked (URL, viewport, steps, result), including console errors and failed requests. If Chrome couldn't run, say so; don't claim the UI was verified.

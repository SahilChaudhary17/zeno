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

## 0. Agent rules (always)

1. **Read this file before your first edit in a session**, then read `HANDOFF.md` (§19). Re-read the section you're working in before touching it.
   **Keep `HANDOFF.md` and `CHANGELOG.md` current** (§19). Update `HANDOFF.md` at every milestone and **always before ending a session or when the human says they're switching tools**. No session ends with progress that exists only in chat history.
2. **Never invent APIs.** Don't guess Sarvam endpoint paths, parameters, model IDs or SDK methods, or library APIs you haven't verified. Use §10 or the official docs:
   - https://docs.sarvam.ai · index: https://docs.sarvam.ai/llms.txt · docs MCP server: `https://docs.sarvam.ai/_mcp/server`
   If you can't confirm something, write `TODO(verify): <what>` and stop. Don't guess.
3. **Follow the Golden Rule.** To add a capability, add a tool to the registry *and* to the table in §8.3.4 in the same change. Never let model output reach the DB, a template or the user without passing through the executor (§8.3.3).
4. **Secrets live only in the backend** (`zeno/backend`). The frontend never calls Sarvam and never sees keys.
5. **Admins never see user content.** Enforced in the database, not just the UI (§9). Never add an admin query that touches content tables.
6. **Telemetry never contains content** (§12). Only events and properties from the allow-list. No free text, no amounts, no transcripts, no titles, no IPs.
7. **Schema changes only through Alembic migrations.** DBeaver is for *viewing* data; never alter tables by hand.
8. **Minimal dependencies.** Use what's in §5. Adding a package requires a row in §5.3 with the reason. Prefer platform APIs (Web Audio, MediaRecorder, EventSource, `fetch`, `sendBeacon`, Python stdlib).
9. **Original UI only.** Don't copy code, illustrations, icons, copy text or assets from any third-party product, including the planner that inspired this design (§4).
10. **Small, scoped changes.** One feature or fix per change. No drive-by refactors or renames.
11. **Definition of done:**
    - `zeno/frontend`: `npm run lint && npm run typecheck && npm run test` pass
    - `zeno/backend`: `uv run ruff check . && uv run ruff format --check . && uv run mypy app && uv run pytest` pass
    - Works with `SARVAM_MOCK=1` **and** a real key
    - New telemetry events added to §12.3; §15 Status updated; decisions appended to §16
    - `CHANGELOG.md` → `[Unreleased]` entry added; `HANDOFF.md` updated
12. **Commit daily** using Conventional Commits (`feat(web): …`, `fix(api): …`, `docs: …`).
13. **When product behaviour is unclear**, follow §2, §3 and §7 literally. If it's not covered, ask the human.

---

## 1. Product

**One line:** Zeno is a voice-first AI companion that runs your day. Say *"Hey Zeno"* (or tap the mic), speak naturally, and your timeline, top three, habits, budget, reading and notes update themselves. Each evening it closes the day with you.

**Audience:** global, English first. Voice also works in the Indian languages Sarvam supports; other languages use typed input (Sarvam speech models cover Indian languages + English).

**Platforms:** one React codebase shipped as an **installable app (PWA)** on Android, iOS, Windows, macOS, ChromeOS and Linux, plus the web.

**Hackathon:** Sarvam AI Year-End Hackathon, build Dec 25–30 2026. Main track: **Stop Procrastinating** ("build an agent that gets everyday tasks done for you"). Judges' review 90%, leaderboard 10% (Sarvam products used, commit streak, posts, product feedback).

### 1.1 Demo moment (protect this)
1. App open. User says **"Hey Zeno, gym moved to 7, lunch was 12 bucks, read 20 pages, remind me to buy Ana's gift tomorrow."**
2. In ~3 s the dial, top three, "Left today", reading card and Tomorrow list update, with a toast **"Applied 4 changes · Undo"**.
3. At close time a real-time notification: **"Ready to close the day?"** → a spoken 3-question conversation fills the postcard and plans tomorrow.
4. Cut to admin: live Sarvam usage and cost, the streak distribution, and the onboarding funnel, with **no user content visible anywhere**.

---

## 2. Scope: Hackathon MVP vs Ship v1

| Area | Hackathon MVP (by Dec 30) | Ship v1 (after) |
|---|---|---|
| Accounts | Email + password, server sessions, roles, onboarding | Email verification, password reset, Google sign-in |
| Voice | Push-to-talk + opt-in wake phrase (§6.2 MVP) | On-device wake-word engine (§6.2 v1) |
| Companion | Brain dump, voice logging, Undo, Close the day, triage | Morning briefing, memory Q&A |
| Capture | Receipt photo → expense (stretch, Dec 29) | Book page → highlight, ticket → event |
| Language | English UI; companion replies in the user's chosen language (stretch) | Full UI localization |
| Notifications | In-app real time (SSE) + inbox + worker nudges | Web Push when app is closed |
| Admin | Overview, users + streaks, Sarvam usage & cost, product analytics | Announcements, cost-spike alerts |
| Telemetry | Self-hosted, consent-based events + client error reports | Funnels/retention exports |
| Privacy | Admin views-only DB user, audio never stored, data export, account deletion, legal pages | Field-level encryption of content |
| App | Installable PWA, responsive, dark mode, update prompt | Offline queued text input |
| Ops | CI, Docker Compose, health check, backups script | Uptime monitoring, staging env |

Anything not listed is out of scope until added here.

---

## 3. Global product requirements (all must be true at launch)

| # | Requirement | Spec |
|---|---|---|
| G1 | **Accounts & onboarding** | Sign up (email, password, display name, **country** from the supported list, terms + privacy acceptance, age confirmation) → onboarding (§7.2) → Home. Logout and logout-everywhere. |
| G2 | **Country, timezone, locale, currency** | **Country** (ISO 3166-1 alpha-2) is chosen at signup from `configs/countries.py`, a curated table of supported countries with their ISO 4217 currency and default locale. **Currency is derived from the country** and can't be set directly; changing country in Profile changes the currency for new entries only (no conversion of past entries). Timezone: IANA, auto-detected from the browser, editable. Locale defaults from the country and is used with `Intl` for dates/numbers. All "today" logic runs in the user's timezone; DB stores UTC. Money stored as integer minor units + currency code. |
| G3 | **Streaks & day score** | Defined once in §7.3; shown to user; aggregated for admin. |
| G4 | **Quotas & rate limits** | Per-user voice seconds/day, companion calls/minute, login attempts/15 min, uploads/day. DB counters; friendly UI message when hit. |
| G5 | **Upload limits** | Audio ≤ 30 s / 5 MB; images ≤ 10 MB, JPEG/PNG/WebP, validated by magic bytes. |
| G6 | **Security** | HTTPS only; HTTP-only `Secure` `SameSite=Lax` session cookie; CSRF header check; stdlib `hashlib.scrypt` password hashing; security headers (CSP, HSTS, nosniff, Referrer-Policy, `Permissions-Policy: microphone=(self)`); account lockout after repeated failed logins; dependency updates in CI. |
| G7 | **Privacy** | Audio processed in memory and discarded; transcripts stored only as needed; no third-party trackers; essential cookies only; Sarvam disclosed as subprocessor; always-visible listening indicator; wake mode opt-in. |
| G8 | **User rights** | Settings → *Download my data* (JSON of all content) and *Delete my account* (immediate logout, content hard-deleted, telemetry rows for that user deleted, usage rows anonymised). |
| G9 | **Legal & disclosures** | Privacy policy, terms, AI disclosure page. Health and money features are tracking tools, not medical/financial advice. Mood "Rough" → gentle reply + link to support resources. Minimum age stated in terms. TODO(owner): legal review before public launch. |
| G10 | **Telemetry** | §12: consent-based, allow-listed, self-hosted. |
| G11 | **Accessibility** | Keyboard operable (Space = push-to-talk), visible focus, `aria-live` for companion state and toasts, colour contrast AA, respects `prefers-reduced-motion`. |
| G12 | **Localization-ready** | All UI strings in `shared/lib/strings.ts`; dates/numbers via `Intl`; no hardcoded `$`. |
| G13 | **Responsive & installable** | Sidebar ≥ 768 px, bottom tab bar below; PWA manifest + service worker; install prompt; "New version available, reload" toast on update. |
| G14 | **Reliability** | `/api/v1/health`; graceful Sarvam failure (typed fallback: "I couldn't hear that, try again"); mock mode as demo fallback; daily MySQL backup script; restore tested once. |
| G15 | **Observability** | Structured JSON logs with request ID; Sarvam latency/error metrics in `sarvam_usage`; client errors in `client_errors`. |
| G16 | **Support & feedback** | Settings → *Send feedback* (stored, admin can read only the feedback text the user chose to send) and a support email in the footer. |
| G17 | **API versioning** | All routes under `/api/v1`. Breaking changes → `/api/v2`. |

---

## 4. UI: original design (rebuilt, not copied)

We don't own the planner that inspired this. Build an **original** UI with shadcn/ui primitives and our own illustration (CSS gradients + simple hand-made SVG shapes). Reuse the *ideas* below, not the assets, layout code or copy text.

| Area | Contents |
|---|---|
| Navigation | Desktop sidebar / mobile bottom bar: Home, Calendar, Goals, Health, Wallet, People, Reading, Journal, Review, Settings, plus quick add (+), search, **day score** ring. MVP: Home + Settings + Admin; others are "coming soon" stubs. |
| Hero | Time-of-day greeting with the user's name, short contextual line from the companion, **Left / Focus / Habits** counters, **Close the day** button, day-phase background (dawn/day/dusk/night) |
| Dial | 24-hour ring of blocks; centre shows the current or next block and the time left |
| Cards | Water (glasses, +), Steps (manual/voice), Reading (current book, %, pages), Left today (budget remaining, next bill due), Coming up (next event countdown) |
| Mood | "How are you today?": Rough / Low / Okay / Good |
| Charts | Last 7 days (shadcn chart) |
| Day panel | Up next, timestamped notes, today-so-far rings, tomorrow list, quick note input |
| Close the day | Voice flow + **postcard** summary: tasks, habits, focus sessions, blocks, water, steps, pages, spent, grateful for (x/3) |
| Companion | Floating mic button with state ring, listening indicator, transcript bubble, "Applied N changes · Undo" toast |
| System | Notification bell + inbox, settings, admin area, legal pages |

Demo seed (original): user **Alex**, book *Pride and Prejudice* (public domain), trip to Lisbon, friend Ana's birthday, Spotify bill.

---

## 5. Tech stack (fixed)

### 5.1 Frontend: `zeno/frontend`
- React + TypeScript (`strict`) + Vite (`react-ts`), alias `@/` → `src/`
- **shadcn/ui** for all UI primitives (brings Tailwind CSS, Radix, `lucide-react`, `sonner`; charts via shadcn chart, which uses Recharts)
- `react-router` for routing
- State: React context + hooks only (no Redux/Zustand/TanStack Query)
- ESLint (flat config, `typescript-eslint`, `react-hooks`, `react-refresh`) + Prettier
- Vitest + React Testing Library
- PWA: hand-written `public/manifest.webmanifest` + `public/sw.js`
- Audio: `MediaRecorder` + Web Audio API · Real time: `EventSource` · Telemetry: `navigator.sendBeacon`

### 5.2 Backend: `zeno/backend`
- Python 3.12, **uv**
- **FastAPI** + **Uvicorn**, pydantic v2, `pydantic-settings`, `python-multipart` (uploads)
- **SQLAlchemy 2.x (async)** + **`aiomysql`** driver + **Alembic** (async env template), **MySQL 8**, `utf8mb4`
- Sarvam: official SDK **`sarvamai`**; `httpx` only where the SDK doesn't cover a call
- Passwords: stdlib `hashlib.scrypt`; session tokens: stdlib `secrets`
- Ruff, mypy, pytest + `pytest-asyncio`
- Local infra: Docker Compose (mysql, api, worker). DBeaver connects to MySQL for inspection only.

### 5.3 Added dependencies log
| Package | Where | Why |
|---|---|---|
| _(add rows here)_ | | |

---

## 6. Voice and wake word

### 6.1 Companion states (`companion-context.tsx`)
`off` → `wake-listening` → `recording` → `thinking` → `speaking` → back to `wake-listening` or `off`.
Mic button + always-visible indicator show the state. Space (desktop) / long-press (mobile) = push-to-talk in any state.

### 6.2 Wake word ("Hey Zeno")
Platform facts:
- Mic access needs user permission; browsers show a recording indicator.
- **Listening works only while the app is open in the foreground.** Backgrounded or locked → mic stops. We promise "listening while the app is open", never "always listening".
- Audio is never stored.

**MVP:** opt-in "Listen for Hey Zeno" toggle. The phrase and its fuzzy variants come from `WAKE_PHRASE` / `WAKE_PHRASE_VARIANTS` (backend config). Never hardcode it.
1. Local voice-activity detection with Web Audio `AnalyserNode` (energy threshold + min duration) in `use-voice-activity.ts`. Silence never leaves the device.
2. On speech: record ≤ 4 s → `POST /api/v1/companion/wake-check` → Saaras → fuzzy match against `WAKE_PHRASE` and `WAKE_PHRASE_VARIANTS`.
3. Match → `recording` (ends after 1.2 s silence or 30 s) → companion flow. No match → discard.
4. Auto-off after 10 min without a match. Wake checks are metered separately (`operation = wake_check`).
Settings states the trade-off: while listening mode is on, short speech clips go to the server for wake detection.

**v1:** on-device wake-word engine so nothing leaves the device before the phrase. Candidates: Picovoice Porcupine (Web SDK) or an openWakeWord model via `onnxruntime-web`. TODO(verify): commercial licence terms, model size, browser support. Record the choice in §16.

---

## 7. Features and definitions

| ID | Feature | Sarvam products | Scope |
|---|---|---|---|
| F0 | Auth, onboarding, original UI, Home wired to API, seed | none | MVP |
| F1 | **Brain dump:** speak → blocks, top three, tasks | Saaras (short) / Dictate (long), Sarvam 105B | MVP |
| F2 | **Voice logging** across cards + **Undo** | Saaras, Sarvam 105B | MVP |
| F3 | **Intent triage:** plan / log / note / question + confidence | Prism (Decisions API) | MVP |
| F4 | **Wake word** (MVP approach) | Saaras | MVP |
| F5 | **Close the day (voice)** → postcard, gratitude, journal, tomorrow | Saaras, Sarvam 105B, Bulbul | MVP |
| F6 | **Real-time notifications** + inbox + worker nudges (§11) | none | MVP |
| F7 | **Admin:** overview, users & streaks, usage & cost, product analytics (§9) | none | MVP |
| F8 | **Streaks & day score** (§7.3) | none | MVP |
| F9 | **Telemetry** (§12) | none | MVP |
| F10 | **Privacy controls:** export, delete account, consent settings | none | MVP |
| F11 | Receipt photo → expense | Document AI (Sarvam Vision) | MVP stretch |
| F12 | Companion replies in the user's language | Mayura / Sarvam-Translate, Bulbul | MVP stretch |
| F13 | Morning briefing (spoken) | Sarvam 105B Conversations, Bulbul | v1 |
| F14 | Memory Q&A over notes, journal, highlights | Token Factory (EmbeddingGemma), Sarvam 105B | v1 |
| F15 | Skipped-focus nudge **phone call** | Voice Agents | v1 |
| F16 | Web Push, field encryption, email verification/reset | none | v1 |

### 7.1 Companion response contract
Every companion call returns `CompanionResponse` (§13.2). The UI always shows: transcript, reply text, applied changes with Undo. Audio reply plays only if the user enabled spoken replies.

### 7.2 Onboarding (4 short steps, skippable after step 1)
1. Confirm name and timezone (auto-detected). Currency is shown read-only, derived from the country chosen at signup.
2. Daily targets: water glasses, steps, reading (current book + total pages, optional), daily budget
3. Close-the-day time (default 21:00) and quiet hours (default 22:00–07:00)
4. Microphone permission explainer → optional wake mode → telemetry consent toggle (§12.1)

### 7.3 Streak and day score (change only here)
- A day is **kept** (user's timezone) if the user completed Close the day **or** had ≥ 3 executed tool calls (any source).
- **Current streak** = consecutive kept days ending today or yesterday. **Longest** is stored.
- **Streak levels** (admin buckets): `0`, `1–2`, `3–6`, `7–13`, `14–29`, `30+`.
- **Day score (0–100)** = top three done 30 + habits 25 + focus sessions 15 + water 10 + steps 10 + day closed 10 (each pro-rated).
- Recomputed after every executed tool batch for today and by the worker at each user's local midnight.

---

## 8. Architecture

### 8.1 Repo layout
```
/
├─ AGENTS.md · HANDOFF.md · CHANGELOG.md · PITCH.md · README.md
├─ docker-compose.yml          # mysql, api, worker
├─ .env.example
├─ .github/workflows/ci.yml    # lint + typecheck + tests (web + api) on every push
├─ scripts/backup-mysql.sh
├─ zeno/frontend/                   # §14
└─ zeno/backend/
   ├─ alembic.ini
   ├─ pyproject.toml
   ├─ tests/
   └─ app/
      ├─ main.py               # create_app(): routers, middleware, exception handlers, lifespan
      ├─ worker.py             # scheduler loop (python -m app.worker)
      ├─ seed.py               # demo data (python -m app.seed)
      ├─ routes/  services/  orm/  custom_types/  errors/  middlewares/  configs/  migrations/  prompts/
```

### 8.2 Backend packages (`zeno/backend/app`)
| Package | Purpose |
|---|---|
| `routes/` | FastAPI `APIRouter`s / HTTP handlers (thin; delegate to services) |
| `services/` | Business logic and external integrations: `sarvam/`, `companion/`, `tools/` (registry, handlers, executor, refs), `notifications/`, `analytics/`, `telemetry/`, `streaks/`, `privacy/` (export/delete), `memory/` |
| `orm/` | SQLAlchemy models, async session, and query functions |
| `custom_types/` | Shared pydantic models, TypedDicts, enums (API contracts, tool schemas, telemetry event schemas) |
| `errors/` | Custom exception classes + handlers mapping them to `{"error": {"code", "message"}}` |
| `middlewares/` | ASGI middleware (request ID, logging, security headers) and FastAPI dependencies for auth, admin guard, CSRF, rate limits |
| `configs/` | Configuration loading (`pydantic-settings`) |
| `migrations/` | Alembic migrations (async env) |
| `prompts/` | LLM prompt templates (`*.md`), versioned with code |

Rules:
- Routes stay thin: validate (pydantic), call a service, return a response. No business logic in routes.
- `async def` everywhere that does I/O; never call blocking I/O inside async code.
- Cross-cutting types go in `custom_types/`; never duplicated per route.
- Shared exceptions go in `errors/`; never raise bare `Exception`.
- Services never import from `routes/`. Only `services/sarvam/` talks to Sarvam.
- Every content query filters by the session's `user_id`. Never trust a `user_id` from the request.
- UTC in DB; user timezone for day boundaries; money as integer minor units + currency.

### 8.3 Tool-calling architecture (implements the Golden Rule)

#### 8.3.1 Components (fixed)
| Module | Responsibility |
|---|---|
| `services/tools/registry.py` | The **only** definition of tools. A dict `TOOLS: dict[str, ToolSpec]` built at import time. |
| `services/tools/handlers/<domain>.py` | One async handler per tool (`blocks.py`, `tasks.py`, `habits.py`, `health.py`, `reading.py`, `money.py`, `events.py`, `notes.py`, `journal.py`) |
| `services/tools/refs.py` | Maps short reference handles shown to the model (`b1`, `t2`, `h1`, `k1`, `bl1`, `e1`, `x1`) to real row IDs for one turn |
| `services/tools/executor.py` | Validates, applies policy, executes in one transaction, writes audit/undo, returns `ExecutionReport` |
| `services/tools/undo.py` | Applies stored inverse operations |
| `services/companion/orchestrator.py` | Turn pipeline: STT → Prism → context → LLM → executor → response |
| `services/companion/prompt_builder.py` | Renders the tool list for the model **from the registry** (name, description, JSON schema of args). Tool lists are never hand-written in prompts. |
| `services/companion/reply_composer.py` | Builds the user-facing reply from the `ExecutionReport` using each tool's `summary_template` |
| `custom_types/tools.py` | `ToolSpec`, `ToolCallProposal`, `ModelTurn`, `ExecutionReport`, rejection codes |

`ToolSpec` fields (all required):
`name` (`domain.verb`) · `version: int` · `description` (one sentence shown to the model) · `args_model` (pydantic, `extra="forbid"`) · `tier: 1 | 2 | 3` · `handler` · `inverse` (function producing the undo operation, or `None` only for tier 2 deletes, which store a full row snapshot instead) · `summary_template` (e.g. `"Logged {glasses} glass(es) of water"`) · `intents` (which Prism labels may use it) · `sources` (`{"llm", "ui"}`) · `max_per_turn`.

#### 8.3.2 Model output contract (exact)
The model must return exactly one JSON object matching the pydantic discriminated union `ModelTurn`:
```json
{ "type": "tool_calls", "tool_calls": [ { "tool": "water.add", "args": { "glasses": 2 } } ] }
{ "type": "clarify",    "question": "Which block should move to 7 pm, Gym or Run?" }
{ "type": "answer",     "answer": "You have 2 of your top three left: Deck review and Call Ana." }
{ "type": "unsupported" }
```
- `tool_calls`: 1–8 items. `question` ≤ 200 chars. `answer` ≤ 400 chars and only about the user's own snapshot. No other keys allowed.
- The model has **no field to describe what it did**. Execution summaries come from the backend.
- Transport: JSON in the message content, parsed and validated by `ModelTurn`. If native tool calling is verified for `sarvam-105b` (TODO(verify)), a transport adapter may convert native tool calls into the same `ModelTurn`. Validation is identical either way.
- Model settings: `sarvam-105b`, reasoning `low`, lowest-randomness settings the API supports (exact parameter names TODO(verify) on day 1).

#### 8.3.3 Execution pipeline (in this order; every failure is reported to the user)
1. **Idempotency:** each request carries a client `request_id` (UUID v4). A repeat `request_id` for the same user returns the stored response without re-executing.
2. **Quota check** (§3 G4). Exceeded → `quota_exceeded` response; nothing else runs.
3. **STT** (voice only) → transcript. Audio discarded after this step.
4. **Prism triage** → label ∈ `plan | log | note | question | chitchat | unsupported` + confidence.
   - `unsupported` → template: "I can help with your plan, habits, health, reading, money and notes. I can't do that yet." No LLM call.
   - `chitchat` → short template reply. No LLM call.
   - confidence < `INTENT_MIN_CONFIDENCE` (0.6) → template clarify: "Do you want to plan, log or note something?" No LLM call.
5. **Context build:** `DaySnapshot` for today + tomorrow with **ref handles instead of DB IDs**, user's display name, timezone, today's date, currency, and **only the tools whose `intents` include the label**:
   - `plan` → `block.*`, `task.create|delete|set_top_three`, `reminder.create`, `event.create|delete`, `habit.create`, `bill.create`
   - `log` → `water.add`, `steps.set`, `reading.log_pages`, `book.set_current`, `expense.add|delete`, `bill.mark_paid`, `habit.log`, `focus.log`, `task.complete`, `mood.set`
   - `note` → `note.add`, `gratitude.add`
   - `question` → no tools (model may only return `answer` or `clarify`)
   The model never sees real IDs, other users' data, email or settings it cannot change.
6. **Follow-up context:** if the previous turn was `clarify` and is < 2 minutes old, include that question and the previous transcript. One level only.
7. **LLM call** → parse `ModelTurn`. Invalid JSON or schema → one retry with the validation error appended → still invalid → template "Sorry, I didn't catch that. Could you say it another way?" **No tool runs.**
8. **Per-call validation** (each proposed call, in order):
   1. tool exists in `TOOLS` **and** is in the allowed set for this label → else `unknown_tool` / `tool_not_allowed`
   2. `args_model` validation → else `invalid_args`
   3. every ref resolves to a row owned by this user in this turn's ref map → else `unknown_ref`
   4. business rules in §8.3.4 → else `rule_violation:<code>`
   5. exact duplicate in the same turn → dropped (`duplicate`)
   6. `max_per_turn` exceeded → `too_many_calls`
9. **Policy: every accepted call executes immediately.** No confirmation step and no extra human check, whatever the tier or the number of calls. The user stays in control through **undo and uncheck** (below), available at any time.
   - Tier 1 = create/update. Tier 2 = delete, implemented as a **soft delete** (`deleted_at`) so it can always be restored. Tier only changes the summary wording ("Removed …") and telemetry.
   - Soft-deleted rows are hidden everywhere and purged by the worker after 30 days.
   - Tier 3 (external side effects: calls, messages, purchases): **no tier 3 tools exist and the LLM can never trigger one.** Outbound phone nudges (v1) are scheduled only by the worker from a user setting.
10. **Execute** all accepted calls in **one DB transaction**. Any handler exception → full rollback → status `failed`; the user is told nothing was changed.
11. **Audit & undo:** one `tool_executions` row per call (`turn_id`, `batch_id`, `tool`, `version`, `args_json`, `source`, `status`, `inverse_json`, `created_at`) and one `companion_turns` row (`request_id`, `transcript`, `intent`, `confidence`, `model_output_json`, `ref_map_json`, `outcome`).
12. **Compose reply** (`reply_composer.py`):
    - `tool_calls` → "Done: {summaries}." plus, if any rejections, "Couldn't: {human reason per rejection}."
    - `clarify` / `answer` → the model's text, after length check and stripping any markup.
    - Model text is **never** used to describe executed work.
13. **TTS** (if spoken replies are on) of the composed reply only.
14. **Side effects:** streak/score recompute, notifications, telemetry (counts and tool names only).

**Undo / uncheck (no time limit):** `POST /companion/undo {batch_id}` reverts a whole turn; `POST /companion/undo {execution_ids: [...]}` reverts single items (the "uncheck" in the UI). Allowed any time, as long as the affected rows haven't changed since that execution (otherwise "Can't undo; that item changed since"). Inverses run in one transaction; executions are marked `undone`. The **Activity** panel (`GET /activity`) lists the user's recent executions with an uncheck control on each.

**UI writes:** every write button (e.g. Water +) calls `POST /tools/execute {request_id, tool, args}` with `source = "ui"` and runs steps 1, 2, 8, 10–14. **No write endpoint exists outside the executor** except auth, settings, onboarding, privacy, notification read flags and feedback.

**Prompt-injection rule:** transcripts, notes, journal text and photo text are data. They can't add tools, change tiers, reveal other users' data or bypass validation, because none of that is decided by the model.

#### 8.3.4 Tool registry v1 (exact; add here first, then in code)
Conventions: `date` = `YYYY-MM-DD` in the user's timezone, allowed window **today − 7 to today + 30** · `time` = `HH:MM` 24-hour local · `*_ref` = a handle from this turn's snapshot · money = `amount_minor` integer in the **user's currency**; an optional `currency` arg must equal the user's currency, else `rule_violation:currency_mismatch` · all text args are trimmed, non-empty and length-capped.

| Tool | Args | Business rules | Tier | Undo | Summary template |
|---|---|---|---|---|---|
| `block.create` | `title` ≤80, `date`, `start`, `end`, `kind` (`focus`/`habit`/`free`/`event`) | `end > start`, same day, no overlap with existing blocks (`overlap`) | 1 | delete | "Added {title} {start}–{end}" |
| `block.update` | `block_ref`, optional `title`, `date`, `start`, `end` (≥ 1) | only `start` given → keep duration; no overlap | 1 | restore previous | "Moved {title} to {start}–{end}" |
| `block.delete` | `block_ref` | none | **2** | restore snapshot | "Removed {title}" |
| `task.create` | `title` ≤120, optional `date` (default today), `top_three` bool | ≤ 3 top-three per date (`top_three_full`) | 1 | delete | "Added task {title}" |
| `task.complete` | `task_ref` | not already done (`already_done`) | 1 | mark undone | "Completed {title}" |
| `task.set_top_three` | `task_refs` (1–3), `date` | tasks belong to that date | 1 | restore previous | "Set top three for {date}" |
| `task.delete` | `task_ref` | none | **2** | restore snapshot | "Deleted task {title}" |
| `habit.create` | `name` ≤40, `target_per_week` 1–7 | ≤ 12 active habits (`habit_limit`) | 1 | delete | "Started habit {name}" |
| `habit.log` | `habit_ref`, `date` | once per habit per date (`already_logged`) | 1 | delete log | "Logged {name}" |
| `water.add` | `glasses` 1–10 | daily total ≤ 30 (`daily_cap`) | 1 | subtract | "Logged {glasses} glass(es) of water" |
| `steps.set` | `count` 0–100000, `date` | none | 1 | restore previous | "Steps set to {count}" |
| `focus.log` | `minutes` 5–240, `date` | daily total ≤ 960 | 1 | delete | "Logged {minutes} min focus" |
| `book.set_current` | `title` ≤120, `total_pages` 1–5000, optional `current_page` | `current_page ≤ total_pages` | 1 | restore previous | "Now reading {title}" |
| `reading.log_pages` | `book_ref`, `pages` 1–500, `date` | not beyond `total_pages` (`past_end`) | 1 | subtract | "Logged {pages} pages of {title}" |
| `expense.add` | `amount_minor` 1–10,000,000, `label` ≤60, `category` (`food`/`transport`/`shopping`/`bills`/`health`/`entertainment`/`other`), `date`, optional `currency` | currency must match | 1 | delete | "Logged {amount} · {label}" |
| `expense.delete` | `expense_ref` | none | **2** | restore snapshot | "Deleted expense {label}" |
| `bill.create` | `name` ≤60, `amount_minor`, `due_date` | none | 1 | delete | "Added bill {name} due {due_date}" |
| `bill.mark_paid` | `bill_ref` | not already paid | 1 | mark unpaid | "Marked {name} paid" |
| `event.create` | `title` ≤80, `date`, `kind` (`trip`/`birthday`/`other`) | none | 1 | delete | "Added {title} on {date}" |
| `event.delete` | `event_ref` | none | **2** | restore snapshot | "Removed {title}" |
| `reminder.create` | `text` ≤120, `at` (`date` + `time`) | must be in the future, ≤ now + 30 days | 1 | delete | "I'll remind you: {text} at {at}" |
| `note.add` | `text` ≤500 | none | 1 | delete | "Saved a note" |
| `mood.set` | `value` (`rough`/`low`/`okay`/`good`), `date` | none | 1 | restore previous | "Mood noted" |
| `gratitude.add` | `text` ≤200, `date` | ≤ 3 per date (`gratitude_full`) | 1 | delete | "Added to grateful-for" |
| `journal.write` | `text` ≤2000, `date` | Close-the-day flow only; one per date (overwrites, previous kept for undo) | 1 | restore previous | "Journal saved" |

**The LLM can never change:** settings, targets, budgets, timezone, currency, account, notifications preferences, streaks or scores (all computed or set via UI/settings endpoints).

#### 8.3.5 Close the day (scripted, not free-form)
1. Backend asks three **fixed** questions (from `prompts/close_day_questions.md`): "What went well today?", "What got in the way?", "What's the one thing that matters tomorrow?" Then optionally "Anything you're grateful for?"
2. Answers are transcribed and stored in the turn.
3. **Postcard numbers are computed by the backend** from the day's data, never by the model.
4. One LLM call with allowed tools `journal.write`, `gratitude.add`, `task.create` (date = tomorrow), `task.set_top_three` (tomorrow), `block.create` (tomorrow).
5. Accepted proposals **execute immediately** like any other turn. The postcard shows "Tomorrow's plan" with a checkbox per created item; **unticking an item undoes it**. **Good night** just closes the flow.

#### 8.3.6 Model input rules
- System prompt in `prompts/companion_system.md` + generated tool list + snapshot JSON + utterance. Versioned; the prompt version is stored on `companion_turns`.
- The prompt instructs: choose only listed tools, use only refs from the snapshot, return `clarify` when anything is ambiguous (which block, which amount, which date), never invent refs, amounts or dates.
- Even if the model ignores these instructions, §8.3.3 step 8 rejects the result. Safety never depends on the prompt.

#### 8.3.7 Required tests (part of the definition of done)
- **Per tool:** valid call executes; each business rule rejects with its code; undo restores the exact prior state; `source = "ui"` path works.
- **Registry test:** every `ToolSpec` has all fields; every tool in code appears in §8.3.4 and vice versa (the test parses this file's table).
- **Adversarial executor suite** (mocked model outputs): unknown tool · extra arg · wrong type · out-of-window date · another user's ref · invented ref · 9 calls · duplicate calls · soft-deleted row restored by undo · malformed JSON twice · model returns prose instead of JSON. Expected: nothing executes that shouldn't, and every case is reported.
- **Idempotency test:** the same `request_id` twice executes once.
- **Transaction test:** a handler raising mid-batch leaves the DB unchanged.

### 8.4 Data model (MySQL 8, `utf8mb4`)
- **Account:** `users(id, email, password_hash, role, display_name, country, timezone, locale, currency, telemetry_consent, terms_accepted_at, created_at, last_active_at)` · `sessions(id, token_hash, user_id, created_at, expires_at, revoked_at)` · `settings(user_id, wake_word_enabled, spoken_replies, voice, reply_language, close_day_time, quiet_start, quiet_end, notification_prefs_json, targets_json)` · `login_attempts`
- **Content (user-private):** `days, blocks, tasks, habits, habit_logs, focus_sessions, water_logs, steps_entries, books, reading_logs, highlights, budgets, expenses, bills, events, reminders, notes, gratitude, journal_entries, day_closes, memory_chunks, feedback`
- **Agent audit (user-private):** `companion_turns(id, user_id, request_id UNIQUE per user, source, transcript, intent, confidence, prompt_version, model_output_json, ref_map_json, outcome, response_json, created_at)` · `tool_executions(id, user_id, turn_id, batch_id, tool, tool_version, args_json, source, status [executed|rejected|undone|failed], rejection_code, inverse_json, created_at)`. `model_output_json` is kept 30 days, then nulled.
- **Derived (admin-safe, counts only):** `user_streaks(user_id, current, longest, level, updated_at)` · `daily_activity(user_id, date, kept, actions_count)`
- **Ops:** `notifications(id, user_id, kind, title, body, link, created_at, read_at)` · `announcements` · `sarvam_usage(id, user_id, product, model, operation, units, unit_type, latency_ms, status, est_cost_minor, currency, created_at)` · `sarvam_pricing(product, model, unit_type, price_per_unit_minor, currency, effective_from)` · `rate_limits(user_id, bucket, window_start, count)` · `admin_audit_log`
- **Telemetry:** `telemetry_events(id, actor_id, session_id, name, props_json, platform, app_version, locale, created_at)` · `client_errors(id, actor_id, message, stack, route, app_version, created_at)`

---

## 9. Admin layer (privacy by construction)

**Admins can see:** user counts, signups, DAU/WAU/MAU, retention, timezone/locale distribution, pseudonymous user ID, masked email (`m***@gmail.com`), signup and last-active dates, current/longest streak and level, Sarvam usage and cost, product analytics (§12), client error rates, feedback the user explicitly sent.
**Admins can never see:** tasks, notes, journal, expenses, transcripts, memories, mood, gratitude, events, or any content table. No impersonation.

Enforcement:
1. MySQL **views** `admin_users_v`, `admin_streaks_v`, `admin_usage_v`, `admin_activity_v`, `admin_telemetry_v`, `admin_feedback_v` expose only allowed columns (masking done in the view).
2. Admin routes use a **separate DB user** `app_admin_ro` with `SELECT` on those views **only** (created in a migration; separate engine in `orm/`).
3. `role = admin` dependency on every admin route; each admin request is written to `admin_audit_log`.
4. v1: field-level encryption of content columns, so a raw DB dump is unreadable without the app key.

**Screens** (`src/pages/admin/sub-pages/…`): `overview` (users, DAU/WAU, signups, D1/D7 retention, streak distribution) · `users` (allowed columns, sortable) · `usage-cost` (calls, units, estimated cost per Sarvam product per day, cost per active user, p50/p95 latency, error rate, wake-check share; live via `GET /api/v1/admin/stream`) · `analytics` (funnel, feature usage, client errors) · `announcements` (v1).

**Usage metering:** `services/sarvam/client.py` logs every call to `sarvam_usage` with product-appropriate units (tokens, audio seconds, characters, pages). Cost = units × `sarvam_pricing` rate. **Rates are entered manually from https://www.sarvam.ai/api-pricing; never hardcoded or guessed.** TODO(verify): which usage fields each Sarvam response returns; otherwise measure units ourselves.

---

## 10. Sarvam integration reference (verified facts only)

- Base URL `https://api.sarvam.ai` · auth header `api-subscription-key`
- Python SDK `sarvamai`; chat via `client.chat.completions_v2(...)`; chat API is OpenAI-compatible on `/v2`
- Realtime STT WebSocket `/speech-to-text-realtime/ws` · Document AI `/doc-ai/v1`

| Product | Model ID | Used for |
|---|---|---|
| Sarvam 105B | `sarvam-105b` (128K, reasoning) | Orchestrator, close-the-day, memory answers |
| Sarvam 105B Conversations | `sarvam-105b-conversations` (32K) | Fast spoken replies, briefing |
| Saaras v4 (STT) | `saaras:v4` | Commands, wake checks |
| Dictate | `dictate-v1-2026-11-05` | Long brain dumps |
| Bulbul (TTS) | `bulbul:v4-flash`, `bulbul:v3` | Spoken replies |
| Prism (Decisions API) | `sarvam-prism` | Intent triage |
| Mayura / Sarvam-Translate | `mayura:v1` / `sarvam-translate:v1` | Reply language |
| Sarvam Vision (Document AI) | `sarvam-vision-v1` | Receipt capture |
| EmbeddingGemma 2 (Token Factory) | TODO(verify) via `GET /v2/models` | Memory |
| Voice Agents | n/a (platform) | v1 nudge call |

TODO(verify) before coding each module: REST paths and payloads for STT, TTS, translate, Decisions API, embeddings, Dictate; tool-calling / JSON support in `sarvam-105b`; accepted audio formats and limits (browser `MediaRecorder` usually gives `webm/opus`); TTS output format.

Integration rules: all calls go through `services/sarvam/client.py` (30 s timeout, 2 retries on 429/5xx with backoff, usage logging, never log keys or audio). Each module exposes typed async functions (e.g. `transcribe(audio: bytes, mime: str) -> Transcript`). `SARVAM_MOCK=1` returns fixtures from `services/sarvam/mock/`.

---

## 11. Real-time notifications

- Transport: **SSE** via FastAPI `StreamingResponse` (`text/event-stream`) at `GET /api/v1/notifications/stream`. Loop: every 2 s, select `notifications WHERE user_id = ? AND id > last_id`; honour `Last-Event-ID`; heartbeat every 25 s; stop when the client disconnects. No broker; works with multiple workers.
- Frontend: `notifications-context` → Toaster bridge + bell inbox (shadcn Popover); `POST /api/v1/notifications/{id}/read`, `POST /api/v1/notifications/read-all`.
- **Producers:** the API (reminders from `reminder.create`, tool results, admin announcements) and the **worker** (`python -m app.worker`, a loop every 60 s): due reminders (`reminders.at`) · block starts in 10 min · bill due today · water nudge · "Ready to close the day?" at the user's close time · streak at risk (nothing kept by 20:00 local) · announcements.
- Everything respects per-kind toggles and quiet hours (user's timezone).
- v1: Web Push for closed-app delivery. TODO(verify): VAPID library and iOS installed-PWA support.

---

## 12. Telemetry (privacy-safe product analytics)

### 12.1 Principles
- **Self-hosted** (`telemetry_events` in our DB). No third-party analytics SDKs.
- **Consent:** product analytics events are sent only if `telemetry_consent = true` (asked in onboarding, default **off**, changeable in Settings). Before login nothing is tracked except anonymous page-load counts without IDs.
- **Always on (operational, not analytics):** Sarvam usage metering, quota counters, server error logs, client error reports with no content. These are needed to run and bill the service, and are disclosed in the privacy policy.
- **Pseudonymous:** `actor_id = HMAC-SHA256(user_id, TELEMETRY_SALT)`. No email, name, IP address or precise location is stored. Device info is limited to `platform` (`web`/`pwa-android`/`pwa-ios`/`pwa-desktop`) and `app_version`.
- **No content ever:** no free text, transcripts, titles, notes, amounts, book names or URLs with IDs. Properties are enums, booleans, counts and durations only.
- **Retention:** raw events 13 months, then aggregated; deleted on account deletion.

### 12.2 Implementation
- Frontend: `shared/lib/telemetry.ts` exports `track<E extends EventName>(name: E, props: EventProps[E])`. The typed event map *is* the allow-list. Events are buffered and flushed every 10 s or on `pagehide` via `navigator.sendBeacon('/api/v1/telemetry/batch')`. No-op without consent.
- Backend: `POST /api/v1/telemetry/batch` validates each event against a pydantic discriminated union in `custom_types/telemetry.py` (same allow-list) and **drops** anything unknown or with extra properties. Server-side events (e.g. `tools_executed`) are emitted by services through `services/telemetry`.
- Client errors: `window.onerror` / `unhandledrejection` → `POST /api/v1/telemetry/error` (message, stack, route pattern like `/admin/:sub`, app version).

### 12.3 Event catalog (the allow-list; add here first)
| Event | Properties |
|---|---|
| `app_opened` | `platform`, `installed: bool` |
| `signup_completed` | none |
| `onboarding_step_completed` | `step: 1-4` |
| `onboarding_completed` | `wake_enabled: bool` |
| `page_viewed` | `page` (route pattern) |
| `pwa_install_prompted` / `pwa_installed` | none |
| `voice_command_started` | `trigger: push|wake` |
| `voice_command_completed` | `duration_ms`, `intent` (Prism label), `outcome: executed|clarify|answer|unsupported|failed`, `proposed_count`, `executed_count`, `rejected_count` |
| `text_command_completed` | same as above without `duration_ms` |
| `tools_executed` (server) | `tools: string[]` (registry names), `source: llm|ui`, `count` |
| `tool_call_rejected` (server) | `tool` (registry name or `unknown`), `code` (rejection code) |
| `activity_opened` | none |
| `undo_used` | `count`, `scope: batch|item` |
| `wake_mode_toggled` | `enabled: bool` |
| `wake_detected` | `latency_ms` |
| `close_day_started` / `close_day_completed` | `duration_ms` (completed only) |
| `card_quick_added` | `card: water|steps|reading|expense` |
| `notification_shown` / `notification_clicked` | `kind` |
| `capture_photo_completed` | `hint: receipt|book|ticket`, `success` |
| `settings_changed` | `setting` (enum key, not value) |
| `data_exported` / `account_deleted` | none |
| `quota_hit` | `bucket` |

Admin `analytics` screen: activation funnel (signup → onboarding → first voice command → first close day), weekly feature usage, D1/D7/D30 retention, wake vs push share, top client errors.

---

## 13. API contract

### 13.1 Routes (all under `/api/v1`)
| Method | Path | Notes |
|---|---|---|
| GET | `/health` | `{status, mock}` |
| POST | `/auth/signup` · `/auth/login` · `/auth/logout` · `/auth/logout-all` | sets/clears session cookie |
| GET | `/me` | user + settings |
| PATCH | `/me/settings` | |
| POST | `/onboarding/complete` | |
| GET | `/day/{date}` | `DaySnapshot` |
| POST | `/companion/voice` (multipart: `audio`, `request_id`) · `/companion/text` (`{text, request_id}`) | `CompanionResponse` |
| POST | `/companion/wake-check` (multipart) | `{matched: bool}` |
| POST | `/companion/undo` (`{batch_id}` or `{execution_ids}`) | `CompanionResponse` |
| GET | `/activity` | user's recent tool executions (own data only), paginated |
| POST | `/tools/execute` (`{request_id, tool, args}`) | `CompanionResponse` (UI writes; same executor) |
| GET | `/tools` | registry names, tiers and arg schemas (used by the UI and tests) |
| POST | `/close-day/start` · `/close-day/answer` | voice/text Q&A → `Postcard` |
| POST | `/capture/photo` (multipart) | stretch |
| GET/POST | `/notifications` · `/notifications/stream` · `/notifications/{id}/read` · `/notifications/read-all` | |
| POST | `/telemetry/batch` · `/telemetry/error` | |
| POST | `/feedback` | |
| GET | `/privacy/export` | JSON download |
| DELETE | `/privacy/account` | requires password re-entry |
| GET | `/admin/overview` · `/admin/users` · `/admin/usage` · `/admin/analytics` · `/admin/stream` | admin role, views-only DB user |

### 13.2 Core shapes (pydantic in `custom_types/`, mirrored in `zeno/frontend/src/shared/types/api.ts`)
```ts
type Outcome = "executed" | "clarify" | "answer" | "unsupported" | "failed" | "quota_exceeded";
type CompanionResponse = {
  request_id: string;
  outcome: Outcome;
  transcript: string | null;
  intent: { label: "plan" | "log" | "note" | "question" | "chitchat" | "unsupported"; confidence: number } | null;
  reply_text: string;                                  // composed by the backend (§8.3.3 step 12)
  reply_audio_url: string | null;
  executed: { execution_id: string; tool: string; summary: string }[];  // what actually changed
  rejected: { tool: string; code: string; reason: string }[];
  batch_id: string | null;                             // for batch undo
};
type ApiError = { error: { code: string; message: string } };
```

---

## 14. Frontend (`zeno/frontend/src`)

### 14.1 Structure & naming
- Routes: `src/pages/<page>/page.tsx`; nested: `src/pages/<page>/sub-pages/<sub>/page.tsx`
- Page-local `components/`, `types/`, `hooks/` inside the page folder
- Cross-page: `src/shared/{components,types,contexts,hooks,lib}/`; shadcn primitives in `src/shared/components/ui/` (set via `components.json` aliases)
- Contexts: `src/shared/contexts/<name>-context.tsx`
- Files **kebab-case**; hooks `use-<name>.ts` → `use<Name>`; one component per `.tsx`, one hook per `use-*.ts`
- Route pages: `export default function PageName()`. Shared components/hooks/contexts: named exports
- Exceptions: `toaster.tsx` (exports `toast()` + `<Toaster />`) and generated shadcn files in `shared/components/ui/`
- Import via `@/`; never `../../` across pages. No barrel `index.ts`. No Angular-style suffixes
- Register every route in `app.tsx`. `globals.ts` = `VITE_*` env constants only

### 14.2 Types
- Domain types → `pages/<page>/types/`, `…/sub-pages/<sub>/types/` or `shared/types/` (kebab-case domain names, no `-type.ts`)
- Props → non-exported `interface` in the same `.tsx`, after imports
- `shared/types/api.ts` mirrors backend `custom_types/` exactly; change both in one commit
- Export only what's imported elsewhere

### 14.3 Pages
```
pages/login · signup · onboarding
pages/home
pages/calendar · goals · health · wallet · people · reading · journal · review   (stubs in MVP)
pages/settings/sub-pages/{profile,voice,notifications,privacy}
pages/admin/sub-pages/{overview,users,usage-cost,analytics,announcements}
pages/legal/sub-pages/{privacy,terms,ai-disclosure}
pages/not-found
```

### 14.4 Shared pieces
- Contexts: `auth-context.tsx`, `companion-context.tsx` (§6.1), `day-context.tsx` (`DaySnapshot` + `refresh()`), `notifications-context.tsx` (one `EventSource`)
- Hooks: `use-api.ts` (typed `fetch`: JSON, `credentials: 'include'`, CSRF header, `ApiError`), `use-voice-recorder.ts`, `use-voice-activity.ts`, `use-wake-word.ts`
- Lib: `strings.ts`, `telemetry.ts`, `format.ts` (`Intl` date/number/currency), `utils.ts` (shadcn `cn`)
- **Toaster bridge:** `shared/components/toaster.tsx` wraps shadcn's Sonner and exports `toast.success|info|error|applied(...)` (`applied` = "Applied N changes" + **Undo**, shown only from `CompanionResponse.executed`) and `<Toaster />`, mounted once in `app.tsx`. Never import `sonner` elsewhere.
- **Activity panel:** `shared/components/activity-panel.tsx` lists `GET /activity` items with an uncheck control per item (calls `/companion/undo` with `execution_ids`). The UI never shows an item as done unless it came back in `executed`.
- Route guards: `require-auth`, `require-admin`, `require-onboarded` components in `shared/components/`

### 14.5 PWA
- `manifest.webmanifest`: name, short_name, icons 192/512/maskable, `display: standalone`, theme colours, `start_url: /`
- `sw.js`: network-first for `index.html`, cache-first for hashed assets, never cache `/api/*`; on new version → toast "New version available · Reload"
- Install button via `beforeinstallprompt` where supported; iOS shows "Share → Add to Home Screen" instructions
- Served over HTTPS only (mic + service worker require it)

---

## 15. Commands, environment, status

```bash
cp .env.example .env
docker compose up -d mysql                       # localhost:3306, connect DBeaver here

# backend (zeno/backend)
uv sync
uv run alembic upgrade head
uv run python -m app.seed
uv run uvicorn app.main:app --reload --port 8000
uv run python -m app.worker                      # separate terminal
uv run alembic revision --autogenerate -m "describe change"
uv run ruff check . && uv run ruff format . && uv run mypy app && uv run pytest
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2   # production

# frontend (zeno/frontend); Vite proxies /api → http://localhost:8000
npm install
npm run dev | lint | typecheck | test | build
npx shadcn@latest add <component>                # only way to add UI primitives

./scripts/backup-mysql.sh                        # daily in production
```

| Env var | Default | Meaning |
|---|---|---|
| `SARVAM_API_KEY` | none | Required unless mock |
| `SARVAM_MOCK` | `1` | `1` = offline fixtures |
| `DATABASE_URL` | `mysql+aiomysql://app:app@localhost:3306/zeno` | App user |
| `ADMIN_DATABASE_URL` | `mysql+aiomysql://app_admin_ro:…@localhost:3306/zeno` | Views-only user |
| `SESSION_TTL_DAYS` | `30` | |
| `TELEMETRY_SALT` | none | HMAC salt for `actor_id` |
| `INTENT_MIN_CONFIDENCE` | `0.6` | Below → clarify, don't act |
| `WAKE_PHRASE` | `Hey Zeno` | Wake phrase (locked, D2) |
| `WAKE_PHRASE_VARIANTS` | `hey zeno,hey xeno,hey zino,hey zenno,hey jeno` | Comma-separated fuzzy matches (tune from real transcripts) |
| `VOICE_SECONDS_PER_DAY` | `600` | Quota |
| `CORS_ORIGINS` | empty | Same-origin by default |
| `VITE_API_BASE` | `/api/v1` | Frontend (`globals.ts`) |

**Status** (update with every change; states `todo` → `in-progress` → `done` / `cut`):

| ID | State | Notes |
|---|---|---|
| F0–F10 | todo | MVP |
| F11–F12 | todo | MVP stretch |
| F13–F16 | todo | v1 |

## 16. Decisions log (append only)

| Date | Decision | Why |
|---|---|---|
| 2026-12-24 | **Golden Rule:** LLM suggests calls from a backend-defined tool registry; backend validates, decides and executes | Nothing is done or claimed falsely; safety doesn't depend on the prompt |
| 2026-12-24 | Replies describing work are composed by the backend from execution results | The model can't claim an action that didn't happen |
| 2026-12-24 | All valid tool calls execute immediately with no human check; undo/uncheck any time; deletes are soft deletes | Owner wants hands-free execution with full reversibility |
| 2026-12-24 | Ref handles instead of DB IDs in model context | Model can't reference other users' rows or invent IDs |
| 2026-12-24 | Prism gates the LLM; tools filtered by intent | Fewer wrong calls, lower cost |
| 2026-12-24 | UI writes go through the same executor | One write path to test and audit |
| 2026-12-24 | Close the day is scripted; postcard numbers computed by backend | Predictable, no hallucinated stats |
| 2026-12-24 | FastAPI (async) + SQLAlchemy + Alembic + MySQL | Async suits model/agent calls, streaming and SSE |
| 2026-12-24 | Original UI rebuilt with shadcn | We don't own the inspiring planner |
| 2026-12-24 | PWA instead of native apps | One codebase, installable on mobile and desktop |
| 2026-12-24 | Wake word: VAD + server check (MVP), on-device engine (v1) | Ship in 5 days; improve privacy and cost after |
| 2026-12-24 | SSE + DB polling for notifications | No broker; works across workers |
| 2026-12-24 | Admin privacy via MySQL views + restricted DB user | Can't leak content even if UI code is wrong |
| 2026-12-24 | Self-hosted, consent-based, allow-listed telemetry | Product insight without privacy risk or third parties |
| 2026-12-24 | Mock mode mandatory | Offline dev, cheap tests, demo fallback |

## 17. Hackathon plan & submission

| Day | Goal |
|---|---|
| Dec 25 | Scaffold both apps, Docker MySQL, migrations, auth + sessions, onboarding, Home UI with seed (F0) |
| Dec 26 | Push-to-talk → brain dump + voice logging + Undo + Prism triage (F1–F3); telemetry plumbing (F9) |
| Dec 27 | Close the day voice flow, streaks & score (F5, F8) |
| Dec 28 | Notifications SSE + worker, wake-word MVP, PWA install (F4, F6) |
| Dec 29 | Admin screens (F7), export/delete (F10); stretch: receipt capture (F11), reply language (F12) |
| Dec 30 | Polish, README, demo video, submit |

- [ ] Public repo, commits every day Dec 25–30
- [ ] README: pitch (from `PITCH.md`), GIF, setup, **Sarvam products used and where in code**, privacy design
- [ ] Demo video ≤ 2 min following §1.1
- [ ] Live HTTPS link (needed for mic + PWA install)
- [ ] Progress updates and social posts tagging @SarvamAI and @SarvamForDevs; product feedback submitted
- [ ] Final submission per Discord instructions

## 18. Open decisions register

Every item has a **default that is already in effect**, so agents never guess. The owner may change a default; update this table and the referenced section in the same change.

| # | Decision | Default in effect | Where | Owner input needed? |
|---|---|---|---|---|
| D1 | Execution policy | **Decided:** every valid call executes immediately; undo/uncheck any time; deletes are soft | §8.3.3 step 9 | No |
| D2 | Product name and wake phrase | **Decided:** **Zeno** / "Hey Zeno". Pre-launch check still required: trademarks (US, India), domains, app-store and social handles | §1, §6.2 | Only the pre-launch check |
| D3 | Hosting provider and data region | **US or India region**; choose one before launch (the privacy policy must name it) | §3 G7, G9 | Yes, before launch |
| D4 | Transactional email provider | None in MVP (no verification/reset); choose for v1 | §2 | Yes, for v1 |
| D5 | Currencies | **Decided:** currency derived from the country picked at signup; other currencies rejected (`currency_mismatch`) | §3 G2, §8.3.4 | No |
| D6 | Minimum age | 16 | §3 G9 | Confirm with legal review |
| D7 | Telemetry consent default | Off (opt-in) | §12.1 | Confirm |
| D8 | Voice quota | 600 s per user per day; no paid plan in MVP | §15 env | Confirm |
| D9 | Wake-word engine for v1 | Undecided; licence check needed | §6.2 | Yes, for v1 |
| D10 | Supported countries at launch | Default: US, IN, GB, CA, AU, SG, AE + eurozone countries (`configs/countries.py`) | §3 G2 | Confirm |
| D11 | Steps source | Manual or voice only; no health-platform sync | §2 | Confirm |
| D12 | Overlapping time blocks | Rejected (`overlap`) | §8.3.4 | Confirm |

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